from pathlib import Path
import ctypes as ct
import tempfile,zipfile,shutil,math
dll=ct.CDLL(str(Path(__file__).with_name('luma.dll')))
for name in ['track','get','mediaJump']:getattr(dll,name).restype=ct.c_double
for name in ['formats','label']:getattr(dll,name).restype=ct.c_char_p
D,I,P=ct.c_double,ct.c_int,ct.c_wchar_p
for name,args in dict(set=[I,D],seek=[D],track=[P],probe=[P],preload=[P,I,I],mapping=[I,I,D,D,I],bandConfig=[I,D,D,D,I,I],addIR=[P,I,I,I,D,I],mediaOpen=[ct.c_void_p],mediaShow=[P,P,P,ct.c_char_p,I],mediaState=[I,D,D]).items():
    getattr(dll,name).argtypes=args
def probe(path):
    return divmod(dll.probe(str(path)),100)
def routes(line):
    for part in line.split():
        x=float(part)
        if not math.isfinite(x):raise ValueError('채널 값 오류')
        ch=int(abs(x))
        yield ch,math.copysign(abs(x)-ch or 1,x)
def package(path,rate,c):
    src=Path(path).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        files=[src]
        if src.suffix.lower()=='.zip':
            root=Path(tmp).resolve()   # Windows may give a short form such as USERNA~1
            files=[]
            with zipfile.ZipFile(src) as z:
                items=z.infolist()
                if len(items)>512 or sum(i.file_size for i in items)>256*1024**2:raise ValueError('ZIP 용량 제한')
                for item in items:
                    parts=item.filename.replace('\\','/').split('/')
                    if any(':' in p or p.strip()=='..' for p in parts):raise ValueError('ZIP 경로 오류')
                    f=root.joinpath(*parts).resolve()
                    if not f.is_relative_to(root):raise ValueError('ZIP 경로 오류')
                    if f.suffix.lower() not in ('.wav','.cfg') or item.is_dir():continue
                    f.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(item) as a,f.open('xb') as b:shutil.copyfileobj(a,b)
                    files.append(f)
        else:root=src.parent
        choices=[]
        configs=[p for p in files if p.suffix.lower()=='.cfg']
        for f in configs or files:
            if configs:
                if f.stat().st_size>1024**2:raise ValueError('CFG 크기 오류')
                lines=[x.strip() for x in f.read_text(encoding='utf-8-sig').splitlines() if x.strip() and not x.strip().startswith(('#',';'))]
                r,ci,co,mask=map(int,lines[0].split())
                if ci!=c or co!=c or mask:continue
                ins,outs=[list(map(float,x.split())) for x in lines[1:3]]
                if len(ins)!=c or len(outs)!=c or len(lines)%4!=3:raise ValueError('CFG 형식 오류')
                paths=[]
                for k in range(3,len(lines),4):
                    file,ch,a,b=lines[k:k+4]
                    wav=(f.parent/file.strip('"')).resolve()
                    if not wav.is_relative_to(root) or wav.suffix.lower()!='.wav':raise ValueError('CFG 상대 WAV 경로 필요')
                    for i,u in routes(a):
                        for j,v in routes(b):
                            if len(paths)>=64:raise ValueError('경로 64개 초과')
                            paths.append((wav,int(ch),i,j,u*v,round((ins[i]+outs[j])*rate/1000)))
            else:
                r,ci=probe(f)
                if ci not in (1,c):continue
                paths=[(f,i%ci,i,i,1.,0) for i in range(c)]
            if paths and r>0:choices.append(((abs(r-rate),ci!=c),f,r,paths))
        if not choices:raise ValueError('호환되는 IR 없음 · 동일 입출력 채널, 마스크 0 필요')
        _,f,r,paths=min(choices,key=lambda x:x[0])
        dll.beginIR()
        try:
            sizes=[]
            for wav,*args in paths:
                n=dll.addIR(str(wav),*args)
                if not n:raise ValueError('IR 읽기 실패 또는 전체 600만 탭 초과')
                sizes.append(n)
            dll.commitIR()
        finally:dll.beginIR()
        return f'{f.name} · {r} → {rate} Hz · {len(paths)} routes · {max(sizes)} taps'

