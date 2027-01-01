from audio_api import *
import tkinter as tk
from tkinter import ttk,filedialog
import sys,time,threading,subprocess,ipaddress,json
root=Path(__file__).resolve().parent.parent
import os,shutil,traceback
data=Path(os.environ['LOCALAPPDATA'])/'LumaStudio'
data.mkdir(exist_ok=True)
if not '--test' in sys.argv:
    for file in ('studio.json','music.db'):
        prev=Path.home()/'Music'/'LumaPlayer'/'Studio'/file
        if prev.is_file() and not (data/file).exists():shutil.copyfile(prev,data/file)
def error_report(t,v,tb):
    (data/'error.log').write_text(''.join(traceback.format_exception(t,v,tb)),encoding='utf-8')
sys.excepthook=error_report
import studio_server as server
import languages as i18n
from languages import tr
test='--test' in sys.argv
shell=tk.Tk()
shell.withdraw()
shell.title('LUMA')
shell.config(bg='#111116')
shell.geometry('1260x810')
shell.minsize(960,610)
shell.iconbitmap(default=str(Path(__file__).with_name('design')/'luma.ico'))
shell.report_callback_exception=error_report
app=tk.Toplevel(shell)
app.withdraw()
app.title('LUMA   ·   고급 오디오 설정')
app.geometry('1250x835')

app.minsize(980,630)
app.withdraw()
bg='#111116'; panel='#202027'; fg='#faf9fc'; mint='#ff795b'; sub='#aaa8b4'
app.config(bg=bg)
app.option_add('*Font','{Malgun Gothic} 10')
def frame(parent,color=panel):
    return tk.Frame(parent,bg=color)
def text(parent,value,size=10,color=fg):
    w=tk.Label(parent,text=value,font=('Malgun Gothic',size,'bold'),bg=parent['bg'],fg=color,anchor='w')
    w.pack(fill='x',padx=14,pady=5)
    return w
def row(parent):
    w=frame(parent,parent['bg']);w.pack(fill='x',padx=10,pady=3);return w
def button(parent,value,fn,primary=False):
    w=tk.Button(parent,text=tr(value),command=fn,relief='flat',bd=0,padx=12,pady=7,cursor='hand2',bg=mint if primary else '#383842',fg=bg if primary else fg,activebackground=mint)
    w.pack(side='left',padx=3);return w
def scale(parent,lo,hi,v,fn):
    w=tk.Scale(parent,from_=lo,to=hi,orient='horizontal',resolution=.1,showvalue=False,highlightthickness=0,bd=0,width=7,sliderlength=14,bg=mint,troughcolor='#494851',activebackground=fg)
    w.set(v);w.configure(command=fn);w.pack(side='left',fill='x',expand=True,padx=8);return w
import random,sqlite3
from tkinter import messagebox,simpledialog
db=sqlite3.connect(':memory:' if test else str((data/'music.db')))
db.executescript("""CREATE TABLE IF NOT EXISTS tracks(path TEXT PRIMARY KEY,fav INTEGER DEFAULT 0,plays INTEGER DEFAULT 0,last REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS lists(name TEXT PRIMARY KEY,items TEXT);""")
favorites={Path(p) for p, in db.execute('SELECT path FROM tracks WHERE fav')}
def persist(name='@queue'):
    db.execute('INSERT OR REPLACE INTO lists VALUES(?,?)',(name,json.dumps(list(map(str,songs)))))
    db.commit()
def remember():
    db.executemany('INSERT OR IGNORE INTO tracks(path) VALUES(?)',[(str(p),) for p in songs])
    persist()
def select_list(name):
    global index,duration
    if not name:return
    if name in ('전체','최근','즐겨찾기'):
        clause={'전체':'ORDER BY path','최근':'WHERE last>0 ORDER BY last DESC','즐겨찾기':'WHERE fav=1'}[name]
        items=[Path(x) for x, in db.execute('SELECT path FROM tracks '+clause)]
    else:
        data=db.execute('SELECT items FROM lists WHERE name=?',(name,)).fetchone()
        if not data:return
        items=list(map(Path,json.loads(data[0])))
    dll.set(7,0);dll.unqueue();index=-1;duration=0;cover()
    songs[:]=items;search.delete(0,'end');refresh()
    title.config(text=tr('곡을 선택하세요'));persist()
def save_list():
    name=simpledialog.askstring(tr('목록'),tr('목록 이름'))
    if name and name not in ('전체','최근','즐겨찾기','@queue'):
        if db.execute('SELECT 1 FROM lists WHERE name=?',(name,)).fetchone() and not messagebox.askyesno(tr('목록 저장'),tr(f'{name} 목록을 덮어쓸까요?')):return
        persist(name);lists();desk.notify('재생목록을 저장했습니다')
def lists():
    picker['values']=[tr(n) for n in ['전체','최근','즐겨찾기']]+[s for s, in db.execute("SELECT name FROM lists WHERE name!='@queue'")]
def star():
    if index<0:return
    p=songs[index];favorites.symmetric_difference_update({p})
    db.execute('UPDATE tracks SET fav=? WHERE path=?',(int(p in favorites),str(p)));db.commit();refresh()
def shuffle():
    global index
    p=songs[index] if index>=0 else None
    rest=songs[index+1:]
    random.shuffle(rest);songs[index+1:]=rest
    if 'desk' in globals():desk.notify(f'남은 {len(rest)}곡을 섞었습니다')
    refresh();persist();queue()
def logplay():
    if index>=0:
        db.execute('UPDATE tracks SET plays=plays+1,last=? WHERE path=?',(time.time(),str(songs[index])));db.commit()
settings=data/'studio.json'

try: prefs=json.loads(settings.read_text())
except Exception:prefs={}
songs=[];index=-1;duration=0;active=False;drag=False;remote=None
top=row(app)
tk.Label(top,text='◉  L U M A     /    NATIVE',bg=bg,fg=mint,font=('Segoe UI',15,'bold')).pack(side='left',padx=8)
mode=ttk.Combobox(top,state='readonly',values=['라이브러리','간편 재생','스튜디오','직접 구성'],width=13)
mode.current(prefs.get('mode',2));mode.pack(side='right',padx=8)
main=frame(app,bg)
library=frame(main);deck=frame(main);dsp=frame(main)
flags=[tk.BooleanVar(value=v) for v in prefs.get('flags',[True,True,False])]
custom=row(app)
def layout(*args):
    for item in (library,deck,dsp):item.pack_forget()
    m=mode.current()
    for child in custom.winfo_children():child.destroy()
    if m==3:
        for name,var in zip(['목록','DSP','순서 반전'],flags):
            tk.Checkbutton(custom,text=tr(name),variable=var,command=layout,bg=bg,fg=fg,selectcolor=panel,activebackground=bg,activeforeground=mint).pack(side='left')
    boxes=[library,deck,dsp]
    if m==3 and flags[2].get():boxes.reverse()
    for box in boxes:
        if box==library and (m==1 or m==3 and not flags[0].get()):continue
        if box==dsp and (m<2 or m==3 and not flags[1].get()):continue
        box.pack(side='left',expand=True,fill='both',padx=5)
mode.bind('<<ComboboxSelected>>',layout)
text(library,'LIBRARY',11,mint)
search=tk.Entry(library,bg=bg,fg=fg,insertbackground=mint,relief='flat')
search.pack(fill='x',padx=12,ipady=7)
listing=tk.Listbox(library,bg=panel,fg=fg,selectbackground=mint,selectforeground=bg,bd=0,highlightthickness=0,width=25,activestyle='none')
listing.pack(fill='both',expand=True,padx=12,pady=8)
visible=[]
import wave
from functools import lru_cache
dll.metadata.argtypes=[P];dll.metadata.restype=P
dll.endpoint.argtypes=[I,D];dll.endpoint.restype=D
@lru_cache(maxsize=20000)
def tags(p):
    return (dll.metadata(str(p)).split('\t')+['']*5)[:5]
def desc(p):
    title,artist,album,genre,year=tags(p)
    return ' · '.join(x for x in [title or p.stem,artist,album,genre,year] if x)
def bits(p):
    if p.suffix.lower()=='.dsf':return 24
    if p.suffix.lower()!='.wav':return 0
    try:
        with wave.open(str(p),'rb') as w:
            return w.getsampwidth()*8 if w.getsampwidth() in (2,3) else 0
    except Exception:return 0
direct=tk.BooleanVar()
actual_bits=0
def hardware():
    n=device.current()-1
    v=dll.endpoint(n,-1)
    if v<0:
        messagebox.showinfo(tr('DAC'),tr('선택한 출력의 하드웨어 볼륨 제어가 지원되지 않습니다.'));return
    value=simpledialog.askinteger(tr('하드웨어 볼륨'),tr('장치 전체에 적용됩니다 (%)'),initialvalue=round(v*100),minvalue=0,maxvalue=100)
    if value is not None and dll.endpoint(n,value/100)<0:messagebox.showerror(tr('DAC'),tr('변경 실패'))
def switch():
    if direct.get():
        if not messagebox.askyesno(tr('PCM Direct'),tr('16/24비트 PCM WAV 및 지원 DAC의 DSF DoP 전용입니다. DSP와 볼륨을 우회해 최대 레벨로 출력합니다. 앰프를 낮췄나요?')):
            direct.set(False);return
        exclusive.set(True);auto.set(True);multi.set(True)
    dll.set(7,0);dll.unqueue()
    if index>=0:choose(index,False)
    elif actual_bits:open_device(48000,2)
def remote_cmd(cmd):
    if (direct.get() or actual_bits) and cmd!='pause':return
    if type(cmd)==int:
        if 0<=cmd<len(songs) and not direct.get():choose(cmd)
    elif cmd=='star':star()
    elif cmd=='shuffle':shuffle()
    elif cmd=='back':dll.seek(max(0,dll.get(0)-10))
    elif cmd=='forward':dll.seek(min(duration,dll.get(0)+10))
    else:
        {'play':play,'pause':lambda:dll.set(7,0),'next':lambda:choose(index+1),'prev':lambda:choose(index-1),'ab':ab,'toggle':irbtn.invoke}[cmd]()


def refresh(*args):
    if app.state()=='withdrawn':return
    listing.delete(0,'end');visible.clear()
    for i,p in enumerate(songs):
        if search.get().casefold() in (str(p)+' '+desc(p)).casefold():
            visible.append(i);listing.insert('end',('★ ' if p in favorites else '')+f'{i+1:02}   {desc(p)}')
    if index in visible:
        n=visible.index(index);listing.selection_set(n);listing.see(n)
search.bind('<KeyRelease>',refresh)
listing.bind('<Double-1>',lambda _:choose(visible[listing.curselection()[0]]) if listing.curselection() else None)
extensions=('.dsf','.wav','.flac','.mp3','.m4a','.aac','.wma','.aif','.aiff','.ogg')
def add(folder=False):
    if folder:
        d=filedialog.askdirectory()
        if not d:return
        items=sorted(p for p in Path(d).rglob('*') if p.suffix.lower() in extensions and p.is_file())
    else:items=map(Path,filedialog.askopenfilenames(filetypes=[('Audio','*.dsf *.flac *.wav *.mp3 *.m4a *.aac *.wma *.aif *.aiff *.ogg')]))
    unique=list(dict.fromkeys(items))
    if not unique:return
    known=set(songs);added=[p for p in unique if p not in known]
    songs.extend(added);remember();refresh();queue()
    desk.notify(f'{len(added)}곡 추가  ·  중복 {len(unique)-len(added)}곡 제외')
    if index<0 and songs and not direct.get():choose(0,False)
    return True
button(top,'＋ 음악',add,True);button(top,'폴더',lambda:add(True))
text(deck,'NOW PLAYING',11,mint)
art=tk.Canvas(deck,width=245,height=162,bg=panel,highlightthickness=0);art.pack(pady=6)
for r in range(78,18,-3):
    art.create_oval(122-r,81-r,122+r,81+r,outline='#486164' if r%2 else '#284347',width=2)
art.create_oval(98,57,146,105,fill=mint,outline='')
art.create_oval(118,77,126,85,fill=panel,outline='')
title=text(deck,'음악을 추가하세요',14);title.config(wraplength=270,height=2)
clock=text(deck,'00:00     /     00:00',10,sub)
pos=scale(row(deck),0,100,0,None)
def press(_):
    global drag
    drag=True
def release(_):
    global drag
    dll.seek(pos.get()*duration/100);drag=False
pos.bind('<ButtonPress-1>',press);pos.bind('<ButtonRelease-1>',release)
rate=48000;channels=2;loadedIR='';tag=0;serial=0;queued=None;source='';sourceformat=''
def pathinfo():
    if not active:return
    fmt={1:'U8',2:'S16',3:'S24',4:'S32',5:'F32'}.get(int(dll.get(8)),'?')
    state='우회' if bypass else 'EQ'+(' + FIR' if loadedIR and wet else '')
    if actual_bits:state=f'DIRECT {actual_bits}bit · 볼륨 우회'
    status.config(text=tr(f'{sourceformat} → {rate} Hz / {channels}ch · {state} → WASAPI {"독점" if actual_ex else "공유"} · {int(dll.get(6))} Hz / {int(dll.get(7))}ch {fmt} · {source}'[:130]))
def nextindex():
    if index<0 or songs[index].suffix.lower()=='.dsf':return -1
    if repeat.current()==1:return index
    if index+1<len(songs):return index+1 if songs[index+1].suffix.lower()!='.dsf' else -1
    return 0 if repeat.current()==2 else -1
def queue():
    global queued,serial
    dll.unqueue();queued=None
    j=nextindex()
    if j<0 or not active or songs[j].suffix.lower()=='.dsf' or (actual_bits and bits(songs[j])!=actual_bits):return
    f=probe(songs[j])
    if target(f)!=(rate,channels) or not f[0]:return
    serial+=1
    if dll.preload(str(songs[j]),serial,int(float(fade.get())*1000)):queued=(serial,j)
def target(f):
    if direct.get():return f
    return (f[0] if auto.get() else 48000,max(2,f[1]) if multi.get() else 2)
def choose(i,start=True):
    global index,duration,active,rate,channels,tag,sourceformat
    if not 0<=i<len(songs):return
    dll.set(7,0);dll.unqueue()
    f=probe(songs[i]);r,c=target(f)
    if not f[0] or c>8:
        index=-1;title.config(text=tr('파일 또는 채널 형식 오류'));return
    sourceformat=f'{f[0]} Hz / {f[1]}ch'
    if songs[i].suffix.lower()=='.dsf':
        if not direct.get():
            status.config(text=tr('DSF는 DoP 호환 DAC에서만 Direct로 선택하세요'));index=-1;return
        if not messagebox.askyesno(tr('DSD over PCM'),tr(f'{device.get()} · {r}Hz 24bit DoP 지원을 확인했나요? 미지원 장치에서는 잡음이 발생합니다.')):
            index=-1;return
        sourceformat=f'DSF {r*16} → DoP'
        active=False
    wanted=bits(songs[i]) if direct.get() else 0
    if direct.get() and not wanted:
        index=-1
        status.config(text=tr('Direct · 16/24비트 PCM WAV만 가능합니다. Direct를 꺼 주세요.'));return
    if (rate,channels,actual_bits)!=(r,c,wanted) or not active:
        if not open_device(r,c,wanted):return
    duration=dll.track(str(songs[i]))
    if duration<0:
        index=-1;title.config(text=tr('파일을 디코딩할 수 없습니다'));return
    tag=0;index=i;refresh()
    cover();title.config(text=desc(songs[i]));pathinfo();queue()
    if start:play()
def play():
    if index<0:
        if songs:choose(0)
        return
    if not active or bool(actual_bits)!=direct.get():return
    if dll.get(2):dll.seek(0);queue()
    if dll.get(0)<.05:logplay()
    dll.set(7,1)

controls=row(deck)
button(controls,'이전',lambda:choose(index-1))
go=button(controls,'재생',lambda:dll.set(7,0) if dll.get(1) else play(),True)
button(controls,'다음',lambda:choose(index+1))
vol=text(deck,'볼륨   35%',10,sub)
def volume(v):
    dll.set(6,float(v)/100);vol.config(text=tr(f'볼륨   {float(v):.0f}%'))
volume(35);volumeSlider=scale(row(deck),0,100,35,volume)
meter=tk.Canvas(deck,width=200,height=6,bg=bg,highlightthickness=0);meter.pack(fill='x',padx=16,pady=8)
text(dsp,'DSP   /   64-BIT',11,mint)
sliders=[];labels=[]
def band(i,name):
    r=row(dsp)
    labels.append(tk.Label(r,text=name,width=8,anchor='w',bg=panel,fg=sub));labels[-1].pack(side='left')
    val=tk.Label(r,width=5,bg=panel,fg=fg,text='0.0');val.pack(side='right')
    def update(v):
        dll.set(i,float(v))
        if i:bands[i-1][1]=float(v)
        val.config(text=f'{float(v):+.1f}')
    sliders.append(scale(r,-12,12 if i else 0,0,update))
for i,name in enumerate(['Preamp','60 Hz','250 Hz','1 kHz','4 kHz','12 kHz']):band(i,name)
bypass=False;wet=True
def ab():
    global bypass
    bypass=not bypass;dll.set(8,bypass);pathinfo();abtn.config(text=tr('보정 우회 중' if bypass else '보정 켜짐'))
def toggle():
    global wet
    wet=not wet;dll.set(9,wet);pathinfo();irbtn.config(text=tr('IR 켜짐' if wet else 'IR 꺼짐'))
r=row(dsp);abtn=button(r,'보정 켜짐',ab,True);button(r,'초기화',lambda:resetEQ())
text(dsp,'CONVOLUTION',10,sub)
def loadir():
    global loadedIR
    p=filedialog.askopenfilename(filetypes=[('Filter','*.wav *.cfg *.zip')])
    if not p:return
    try:result=package(p,rate,channels)
    except Exception as err:messagebox.showerror(tr('IR'),tr(str(err)));return
    ir.config(text=tr(result));loadedIR=p;irbtn.config(state='normal');pathinfo()
r=row(dsp);button(r,'WAV · CFG · ZIP',loadir);irbtn=button(r,'IR 켜짐',toggle);irbtn.config(state='disabled')
ir=text(dsp,'원본 필터 이득 적용',9,sub);ir.config(wraplength=245)
status=text(app,'장치 선택',10,mint)
out=row(app)
device=ttk.Combobox(out,state='readonly',width=28);device.pack(side='left',padx=4)
exclusive=tk.BooleanVar();auto=tk.BooleanVar(value=True);multi=tk.BooleanVar()
def check(r,label,var):
    tk.Checkbutton(r,text=label,variable=var,bg=r['bg'],fg=fg,selectcolor=panel,activebackground=panel,activeforeground=mint).pack(side='left')
check(out,'독점',exclusive);check(out,'원본 Hz',auto);check(out,'다채널',multi)
dll.deviceKey.restype=ct.c_wchar_p
output_ids=[]
current_id=None
actual_ex=False
def scan():
    global output_ids
    selected=output_ids[device.current()] if 0<=device.current()<len(output_ids) else None
    n=dll.scan()
    if n<0 and output_ids:return False
    output_ids=['default']+[dll.deviceKey(i) for i in range(max(n,0))]
    names=[tr('Windows 기본 출력')]+[dll.label(i).decode(errors='replace') for i in range(max(n,0))]
    seen={}
    for i,s in enumerate(names):
        seen[s]=seen.get(s,0)+1
        if seen[s]>1:names[i]=s+' ('+str(seen[s])+')'
    device['values']=names
    device.current(output_ids.index(selected) if selected in output_ids else 0)
    return n>=0
def switch_endpoint(i):
    global current_id,active,source,actual_ex
    previous=current_id;was=bool(dll.get(1));old_mode=actual_ex
    old=output_ids.index(previous) if previous in output_ids else None
    dll.set(7,0)
    device.current(i);profile()
    opened=bool(dll.output(i-1,int(exclusive.get())))
    if opened:
        active=True;current_id=output_ids[i];source='Windows 기본 출력' if device.current()==0 else device.get();actual_ex=exclusive.get()
        dll.set(10,float(delay.get()));pathinfo()
        if was:dll.set(7,1)
        return '출력 전환  ·  '+source
    if old is not None:
        device.current(old);profile();exclusive.set(old_mode)
        if dll.output(old-1,int(old_mode)):
            active=True;source='Windows 기본 출력' if device.current()==0 else device.get();current_id=previous;actual_ex=old_mode;pathinfo()
            if was:dll.set(7,1)
            return '장치를 열 수 없어 이전 출력으로 돌아갔습니다'
    active=False;current_id=None;source=''
    status.config(text=tr('출력 연결 실패 · 다른 장치 또는 공유 모드를 선택하세요'))
    return status['text']

def open_device(r,c,wanted=0):
    global actual_bits,current_id
    global active,rate,channels,source,actual_ex,index,duration
    dll.stopDevice();active=False;index=-1;duration=0
    if not dll.prepare(r,c):
        status.config(text=tr('처리 범위 초과'));return False
    if "desk" in globals():desk.routing=None
    rate,channels=r,c
    actual_bits=wanted;dll.directMode(wanted)
    if loadedIR and not actual_bits:
        try:ir.config(text=tr(package(loadedIR,r,c)))
        except Exception as err:
            ir.config(text=tr('IR 비활성 · '+str(err)));status.config(text=tr('필터를 교체하거나 해제하세요'));return False
    source='Windows 기본 출력' if device.current()==0 else device.get();actual_ex=exclusive.get() or bool(actual_bits)
    active=bool(dll.output(device.current()-1,actual_ex))
    current_id=output_ids[device.current()] if active else None
    if not active:
        status.config(text=tr('장치 열기 실패 · 독점, 원본 Hz, 다채널 설정을 확인하세요'));return False
    dll.set(10,float(delay.get()));pathinfo();return True
def connect():
    i=index;at=dll.get(0);was=dll.get(1)
    r,c=target(probe(songs[i])) if i>=0 else (48000,2)
    if direct.get() and i>=0 and not bits(songs[i]):return
    if open_device(r,c,bits(songs[i]) if direct.get() and i>=0 else 0) and i>=0:
        choose(i,False);dll.seek(at)
        if was:play()
profiles=prefs.get('devices',{})
def profile(*args):
    key='Windows 기본 출력' if device.current()==0 else device.get()
    values=profiles.get(key,[False,True,False,'0'])
    for var,v in zip((exclusive,auto,multi,delay),values):var.set(v)
def apply():
    profiles['Windows 기본 출력' if device.current()==0 else device.get()]=[x.get() for x in (exclusive,auto,multi,delay)]
    connect()
def combo(r,values,width=9):
    w=ttk.Combobox(r,values=values,state='readonly',width=width);w.current(0);w.pack(side='left',padx=3);return w
def showformats():
    w=tk.Toplevel(app);w.title(device.get())
    t=tk.Text(w,width=62,height=23);t.pack()
    t.insert('end',('WASAPI · Reported formats / EX exclusive\n' if i18n.lang=='en' else 'WASAPI · 드라이버 보고 형식 / EX 독점\n')+(dll.formats(device.current()-1).decode() or tr('정보 없음')))
    t.config(state='disabled')
device.bind('<<ComboboxSelected>>',profile)
button(out,'적용',apply,True);button(out,'검색',scan);button(out,'지원 형식',showformats)
options=row(app)
repeat=combo(options,['반복 없음','한 곡','전체 반복'])
def caption(r,s):tk.Label(r,text=tr(s),bg=r['bg'],fg=sub).pack(side='left')
caption(options,' 페이드 s');fade=combo(options,['0','0.5','1','2','3','5','8'],4)
caption(options,' 시작 지연 ms');delay=combo(options,['0','100','250','500','1000','2000'],5)
for v in (fade,repeat):v.bind('<<ComboboxSelected>>',lambda _:queue())
button(options,'셔플',shuffle);button(options,'★',star)
def removeIR():
    global loadedIR
    dll.beginIR();dll.commitIR();loadedIR='';ir.config(text=tr('필터 없음'));irbtn.config(state='disabled');pathinfo()
button(options,'IR 제거',removeIR)
def fixed():
    if messagebox.askyesno(tr('고정 볼륨'),tr('100% 출력으로 전환합니다. 앰프 볼륨을 낮췄나요?')):
        volumeSlider.set(100);volume(100);volumeSlider.config(state='disabled')
button(options,'고정 100%',fixed);button(options,'가변',lambda:volumeSlider.config(state='normal'))
picker=ttk.Combobox(library,state='readonly',width=15);picker.pack(fill='x',padx=10,pady=4,before=search);picker.set('저장 목록 / 기록');lists()
picker.bind('<<ComboboxSelected>>',lambda _:select_list(['전체','최근','즐겨찾기'][picker.current()] if 0<=picker.current()<3 else picker.get()))
button(top,'목록 저장',save_list)
bands=prefs.get('bands',[[v,0,1,-1,0] for v in [60,250,1000,4000,12000]+[1000]*27])
for b in bands:
    if len(b)==4:b.append(0)
def resetEQ():
    for i,b in enumerate(bands):
        b[1]=0;b[4]=0;dll.bandConfig(i,*b)
    for s in sliders:s.set(0)
cross=tk.DoubleVar()
def saveeq():
    path=filedialog.asksaveasfilename(defaultextension='.json')
    if path:Path(path).write_text(json.dumps(dict(bands=bands,pre=sliders[0].get(),cross=cross.get())))
def loadeq():
    path=filedialog.askopenfilename(filetypes=[('EQ','*.json')])
    if not path:return
    try:
        data=json.loads(Path(path).read_text());bs=data['bands']
        if len(bs)!=32 or not -12<=data['pre']<=0 or not 0<=data['cross']<=100:raise ValueError
        for h,d,q,ch,k in bs:
            if not(0<h<=100000 and abs(d)<=12 and .05<=q<=100 and type(ch)==type(k)==int and -1<=ch<=7 and 0<=k<=5):raise ValueError
    except Exception:messagebox.showerror(tr('EQ'),tr('잘못된 설정 파일'));return
    cross.set(data['cross']);dll.set(11,cross.get()/100);sliders[0].set(data['pre'])
    bands[:]=bs
    for i,b in enumerate(bands):
        dll.bandConfig(i,*b)
        if i<5:sliders[i+1].set(b[1]);labels[i+1].config(text=f'{b[0]:g} Hz')
def advanced():
    app.withdraw();shell.deiconify();shell.lift();desk.module='파라메트릭 EQ';desk.nav('사운드')
button(options,'EQ / 채널',advanced,True)
tk.Checkbutton(options,text='Direct',variable=direct,command=switch,bg=bg,fg=fg,selectcolor=panel).pack(side='left')
button(options,'DAC 볼륨',hardware)

def network():
    global remote
    try:
        ip=subprocess.check_output([r'C:\Program Files\Tailscale\tailscale.exe','ip','-4'],text=True,timeout=4,creationflags=subprocess.CREATE_NO_WINDOW).strip()
        if ipaddress.ip_address(ip) not in ipaddress.ip_network('100.64.0.0/10'):raise ValueError
        remote=server.server(ip,True)
        threading.Thread(target=remote.serve_forever,daemon=True).start()
        net.config(text=tr(f'http://{ip}:8765   {server.pin}'),state='disabled')
    except Exception:net.config(text=tr('Tailscale 연결 재시도'))
net=button(top,'원격 켜기',network)
main.pack(fill='both',expand=True,padx=9,pady=8)
def stamp(x):return f'{int(x)//60:02}:{int(x)%60:02}'
import re,queue as mailbox
dll.artwork.argtypes=[P,ct.c_void_p]
lyric_rows=[]
def cover():
    global lyric_rows
    art.delete('photo');lyric_rows=[];art.photo=None
    if index<0:return
    p=songs[index];raw=ct.create_string_buffer(160*160*3)
    for f in (p.parent/'cover.jpg',p.parent/'folder.jpg',p.parent/'cover.png',p):
        if f.is_file() and dll.artwork(str(f),raw):
            art.photo=tk.PhotoImage(data=b'P6\n160 160\n255\n'+raw.raw,format='PPM')
            art.create_image(122,81,image=art.photo,tags='photo');break
    lrc=p.with_suffix('.lrc')
    if lrc.is_file() and lrc.stat().st_size<2**20:
        for line in lrc.read_text(encoding='utf-8-sig',errors='replace').splitlines():
            for m,sec in re.findall(r'\[(\d{1,3}):(\d{1,2}(?:\.\d+)?)\]',line):
                lyric_rows.append((int(m)*60+float(sec),line.split(']')[-1]))
        lyric_rows.sort()
def lyricWindow():
    w=tk.Toplevel(app);w.title('Lyrics');w.config(bg=bg)
    line=text(w,'',16,mint);line.config(wraplength=465,width=34,height=5)
    def sync():
        if not w.winfo_exists():return
        t=dll.get(0)
        line.config(text=next((s for x,s in reversed(lyric_rows) if x<=t),'…' if lyric_rows else tr('같은 이름의 UTF-8 .lrc 파일이 필요합니다.')))
        w.after(150,sync)
    sync()
def mini():
    w=tk.Toplevel(app);w.config(bg=bg);w.title('LUMA Mini');w.attributes('-topmost',True)
    label=text(w,'',11,mint);label.config(width=38)
    r=row(w)
    button(r,'이전',lambda:choose(index-1));button(r,'재생 / 정지',go.invoke,True)
    button(r,'다음',lambda:choose(index+1));button(r,'★',star)
    def sync():
        if w.winfo_exists():label.config(text=title['text']);w.after(500,sync)
    sync()
def move(delta):
    global index
    if not listing.curselection():return
    i=visible[listing.curselection()[0]];p=songs[index] if index>=0 else None
    if delta==0:
        if i==index:
            dll.set(7,0);index=-1;p=None;title.config(text=tr('곡을 선택하세요'));cover()
        songs.pop(i)
    elif 0<=i+delta<len(songs):songs[i],songs[i+delta]=songs[i+delta],songs[i]
    if p:index=songs.index(p)
    persist();refresh();queue()
    if i+delta in visible:
        listing.selection_clear(0,'end');listing.selection_set(visible.index(i+delta))
def backup():
    f=filedialog.asksaveasfilename(defaultextension='.db')
    if f and Path(f).resolve()!=(globals()['data']/'music.db').resolve():
        targetdb=sqlite3.connect(f);db.backup(targetdb);targetdb.close()
def focus():
    w=tk.Toplevel(app);w.title(tr('라이브러리 필터'));w.config(bg=bg)
    fields=[]
    for label in ['곡','아티스트','앨범','장르','연도','파일 경로']:
        r=row(w);caption(r,label);x=tk.Entry(r,width=36);x.pack(side='right');fields.append(x)
    def submit():
        global index
        filt=[x.get().casefold() for x in fields]
        allpaths=[Path(p) for p, in db.execute('SELECT path FROM tracks')]
        result=[p for p in allpaths if all(a in b.casefold() for a,b in zip(filt,tags(p)+[str(p)]))]
        if result:
            dll.set(7,0);index=-1;cover();songs[:]=result;search.delete(0,'end');refresh();persist();title.config(text=tr('곡을 선택하세요'));w.destroy()
        else:messagebox.showinfo(tr('검색'),tr('일치하는 곡이 없습니다.'))
    button(row(w),'대기열에 검색 결과 열기',submit,True)
watchdirs=prefs.get('watch',[])
inbox=mailbox.SimpleQueue()
def monitor():
    while True:
        for folder in tuple(watchdirs):
            try:
                found={p for p in Path(folder).rglob('*') if p.suffix.lower() in extensions and p.is_file()}
                if found:inbox.put(found)
            except OSError:pass
        time.sleep(45)
def collect():
    if not inbox.empty():
        files=inbox.get()
        known={Path(x) for x, in db.execute('SELECT path FROM tracks')}
        new=files-known
        if new:
            db.executemany('INSERT OR IGNORE INTO tracks(path) VALUES(?)',[(str(p),) for p in new]);db.commit()
            picker.set(tr('전체 · 새 곡 '+str(len(new))))
    app.after(2000,collect)
def watch():
    folder=filedialog.askdirectory()
    if folder and folder not in watchdirs:watchdirs.append(folder)
def fullscreen(*a):app.attributes('-fullscreen',not app.attributes('-fullscreen'))
def key(e):
    if e.widget.winfo_class() in ('Entry','TCombobox','Button'):return
    go.invoke();return 'break'
app.bind('<space>',key);app.bind('<F11>',fullscreen);app.bind('<Escape>',lambda _:app.attributes('-fullscreen',False))
app.bind('<Control-f>',lambda _:search.focus_set());app.bind('<Control-Right>',lambda _:choose(index+1));app.bind('<Control-Left>',lambda _:choose(index-1))
menus=tk.Menu(app);app.config(menu=menus)
for name,items in [
 ('라이브러리',[('태그 필터',focus),('폴더 자동 수집 추가',watch),('자동 수집 중지',watchdirs.clear),('DB 백업',backup)]),
 ('대기열',[('위로',lambda:move(-1)),('아래로',lambda:move(1)),('목록에서 제거',lambda:move(0))]),
 ('화면',[('미니 플레이어',mini),('전체 화면   F11',fullscreen),('동기화 가사',lyricWindow)]),
 ('DSP',[('EQ 편집',advanced),('EQ 저장',saveeq),('EQ 열기',loadeq),('IR 열기',loadir)])]:
    m=tk.Menu(menus,tearoff=0);menus.add_cascade(label=name,menu=m)
    for label,fn in items:m.add_command(label=label,command=fn)
if not test:
    threading.Thread(target=monitor,daemon=True).start();collect()


def tick():
    global tag,index,duration,sourceformat
    t=int(dll.get(4))
    if index>=0 and queued and t==queued[0] and tag!=t and queued[1]<len(songs):
        tag=t;index=queued[1];duration=dll.get(5);refresh();logplay()
        f=probe(songs[index]);sourceformat=f'{f[0]} Hz / {f[1]}ch'
        cover();title.config(text=desc(songs[index]));pathinfo();queue()
    if index>=0 and dll.get(2) and nextindex()>=0:
        j=nextindex();index=-1;choose(j)
    now=dll.get(0);running=dll.get(1)
    if not drag:pos.set(min(100,100*now/duration) if duration>0 else 0)
    clock.config(text=stamp(now)+'     /     '+stamp(max(0,duration)))
    go.config(text=tr('정지' if running else '재생'))
    peak=dll.get(3) if running else 0
    meter.delete('all');meter.create_rectangle(0,0,meter.winfo_width()*min(1,peak),7,fill=mint if peak<1 else '#ff7856')
    if remote:
        with server.lock:
            server.last=time.monotonic()
            server.state=dict(queue=[x.stem for x in songs[:1500]],title=title['text'] if index>=0 else '',playing=bool(running),language=i18n.lang,output=source if current_id!='default' else '',rate=int(dll.get(6)),connected=active)
            cmds=list(server.pending);server.pending.clear()
        for t,cmd in cmds:
            if time.monotonic()-t<4:
                remote_cmd(cmd)
    app.after(120,tick)
def select_language(code):
    if code not in ('en','ko'):return
    i18n.lang=code
    def update(node):
        if isinstance(node,(tk.Button,tk.Checkbutton,tk.Label)) and node not in (title,status,ir,net):
            if not hasattr(node,'caption_key'):node.caption_key=node['text']
            node.config(text=tr(node.caption_key))
        elif isinstance(node,tk.Menu):
            for n in range((node.index('end') or 0)+1):
                if node.type(n) not in ('command','cascade'):continue
                if not hasattr(node,'captions'):node.captions={}
                label=node.captions.setdefault(n,node.entrycget(n,'label'))
                node.entryconfigure(n,label=tr(label))
        for child in node.winfo_children():update(child)
    update(app)
    app.title(tr('LUMA   ·   고급 오디오 설정'))
    for box,values in [(mode,['라이브러리','간편 재생','스튜디오','직접 구성']),(repeat,['반복 없음','한 곡','전체 반복'])]:
        n=box.current();box['values']=[tr(v) for v in values];box.current(max(0,n))
    if device.current()>=0:
        n=device.current();device['values']=[tr('Windows 기본 출력')]+list(device['values'])[1:];device.current(n)
    lists();picker.set(tr('저장 목록 / 기록'))
    abtn.config(text=tr('보정 우회 중' if bypass else '보정 켜짐'))
    irbtn.config(text=tr('IR 켜짐' if wet else 'IR 꺼짐'))
    if not loadedIR:ir.config(text=tr('필터 없음'))
    if index<0:title.config(text=tr('음악을 추가하세요'))
    if not remote:net.config(text=tr('원격 켜기'))
    volume(volumeSlider.get())
    if active:pathinfo()
    if 'desk' in globals():
        desk.dismiss_outputs()
        if not desk.query:desk.placeholder(True)
        desk.request()
    if not test and 'desk' in globals():
        prefs['language']=code
        settings.write_text(json.dumps(prefs),encoding='utf-8')



def close():
    dll.shutdownAudio()
    db.close()
    if not test:settings.write_text(json.dumps(dict(language=i18n.lang,widgets=desk.widgets,hidden=list(desk.hidden),activity=desk.activity_mode,pre=sliders[0].get(),feed=cross.get(),sort=desk.order,watch=watchdirs,mode=mode.current(),bands=bands,devices=profiles,flags=[v.get() for v in flags])))
    shell.destroy()
app.protocol('WM_DELETE_WINDOW',app.withdraw)
shell.protocol('WM_DELETE_WINDOW',close)
scan();layout();profile();select_list('@queue')
for i,b in enumerate(bands):
    dll.bandConfig(i,*b)
    if i<5:sliders[i+1].set(b[1]);labels[i+1].config(text=f'{b[0]:g} Hz')
from PIL import Image,ImageDraw,ImageFont,ImageTk,ImageOps
import hashlib
assets=Path(__file__).with_name('design')
WHT='#faf9fc';GREY='#aaa8b4';CORAL='#ff795b';INK='#111116';SIDE='#19191f'
@lru_cache(160)
def font(size,bold,korean,symbol):
    name='segmdl2' if symbol else ('malgunbd' if bold else 'malgun') if korean else 'seguisb' if bold else 'segoeui'
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/(name+'.ttf')),size)
@lru_cache(10)
def asset(file):
    with Image.open(assets/file) as a:return a.copy()
@lru_cache(150)
def thumb(p,n):
    raw=ct.create_string_buffer(160*160*3)
    for f in (p.parent/'cover.jpg',p.parent/'folder.jpg',p.parent/'cover.png',p):
        if f.is_file() and dll.artwork(str(f),raw):
            return Image.frombytes('RGB',(160,160),raw.raw).resize((n,n),Image.Resampling.LANCZOS)
    im=asset('sleeve.png').crop((0,90,800,680)).resize((n,n))
    return ImageOps.colorize(im.convert('L'),'#151326',['#ff9361','#a998f0','#6cc6ba','#fa8c9b','#8cb9f5'][sum(p.parent.name.encode())%5])
from ctypes import wintypes as win
user=ct.windll.user32
user.GetAncestor.restype=win.HWND
def wrapper():
    return win.HWND(user.GetAncestor(win.HWND(shell.winfo_id()),2))
def trim_frame(event=None):
    if event is not None and event.widget is not shell:return
    hwnd=wrapper()
    style=user.GetWindowLongW(hwnd,-16)
    if style&0x00c00000:
        user.SetWindowLongW(hwnd,-16,style&~0x00c00000)
        user.SetWindowPos(hwnd,None,0,0,0,0,0x37)
        dark=ct.c_int(1)
        ct.windll.dwmapi.DwmSetWindowAttribute(hwnd,20,ct.byref(dark),4)
def zoom():
    if shell.attributes('-fullscreen'):shell.attributes('-fullscreen',False)
    else:shell.state('normal' if user.IsZoomed(wrapper()) else 'zoomed')
    trim_frame()
class Desk:
    def __init__(self):
        self.output_popup=None
        self.widgets=prefs.get('widgets',['내 라이브러리','최근 활동','바로가기','자주 듣는 곡'])
        self.hidden=set(prefs.get('hidden',[]));self.activity_mode=prefs.get('activity',0 if db.execute('SELECT 1 FROM tracks WHERE last>0 LIMIT 1').fetchone() else 1)
        self.collections=None;self.editing=False;self.tile_start=0
        self.eq_slot='A';self.alternate=None;self.undo_state=None
        self.module='파라메트릭 EQ';self.band_id=2;self.curve_ch=0;self.points=[];self.routing=None;self.route_id=0
        self.history=[];self.rowhits=[];self.order=prefs.get('sort','추가 순')
        self.restore_volume=35;self.notice='';self.notice_timer=None;self.db_version=-1
        self.page='홈';self.scroll=0;self.query='';self.group=None
        self.targets=[];self.foot=[];self.hot=None;self.dragging=None;self.job=None
        self.c=tk.Canvas(shell,bg=INK,highlightthickness=0)
        self.c.pack(expand=True,fill='both')
        self.moving=None
        self.c.bind('<Double-Button-1>',self.double)
        self.c.bind('<Leave>',lambda e:self.hide_hint())
        self.tip_job=None;self.tipkey=None
        shell.bind('<Map>',trim_frame,add='+')
        shell.bind('<Configure>',trim_frame,add='+')
        self.c.bind('<Configure>',self.resize)
        self.c.bind('<Button-1>',self.click);self.c.bind('<B1-Motion>',self.motion)
        self.c.bind('<ButtonRelease-1>',self.drop);self.c.bind('<Motion>',self.hover)
        shell.bind('<MouseWheel>',self.wheel)
        self.box=tk.Entry(shell,font=('Malgun Gothic',10),bg='#23232b',fg=WHT,insertbackground=CORAL,bd=0,highlightthickness=0)
        self.box.bind('<KeyRelease>',self.find)
        self.box.bind('<FocusIn>',lambda e:self.placeholder(False))
        self.box.bind('<FocusOut>',lambda e:self.placeholder(True))
        self.box.bind('<Escape>',lambda e:self.back())
        self.box.bind('<Return>',self.enter_search)
        self.c.bind('<Button-3>',self.right)
        shell.bind('<Alt-Left>',lambda e:self.back())
        shell.bind('<Control-o>',lambda e:self.importer(False))
        shell.bind('<Control-Shift-O>',lambda e:self.importer(True))
        shell.bind('<Control-q>',lambda e:self.nav('대기열'))
        shell.bind('<Control-s>',lambda e:save_list())
        shell.bind('<Control-m>',lambda e:self.mute())
        self.placeholder(True)
        shell.bind('<Control-f>',lambda e:self.focus_search())
        shell.bind('<space>',lambda e:None if e.widget==self.box else self.toggle())
        shell.bind('<Control-Right>',lambda e:self.step(1));shell.bind('<Control-Left>',lambda e:self.step(-1))
        shell.bind('<F11>',lambda e:shell.attributes('-fullscreen',not shell.attributes('-fullscreen')))
        shell.bind('<Escape>',lambda e:shell.attributes('-fullscreen',False))
        self.last=None;self.lastfoot=None;self.bar=None;self.scrollmax=0
        self.database=[]
        self.poll()
    def placeholder(self,idle):
        if not self.query:
            self.box.delete(0,'end')
            self.box.config(fg=GREY if idle else WHT)
            if idle:self.box.insert(0,tr('곡, 앨범, 아티스트 검색'))
    def find(self,e):
        if e.keysym in ('Escape','Return','Control_L','Control_R'):return
        q=self.box.get().strip()
        if q==self.query:return
        if not q:self.back();return
        if self.page!='검색':self.save_view()
        self.query=q;self.page='검색';self.group=None;self.scroll=0;self.request(100)
    def wheel(self,e):
        if self.page=='사운드' and self.module=='파라메트릭 EQ' and self.hit(e.x,e.y)=='graph':
            self.eq_change(q=round(max(.05,min(100,bands[self.band_id][2]*1.1**(e.delta/120))),3));return
        self.scroll=max(0,min(self.scrollmax,self.scroll-int(e.delta/120)*(270 if self.page=='앨범' else 128)));self.request()
    def nav(self,page,group=None):
        if self.page!=page or group!=self.group:self.save_view()
        self.c.focus_set()
        self.dismiss_outputs();self.editing=False;self.page=page;self.group=group;self.scroll=0;self.query='';self.box.delete(0,'end');self.placeholder(True);self.request()
    def resize(self,e):
        self.dismiss_outputs()
        self.request(55)
    def request(self,ms=5):
        if self.job:shell.after_cancel(self.job)
        self.job=shell.after(ms,self.render)
    def hit(self,x,y):
        for a,b,r,h,fn in reversed(self.targets+self.foot):
            if a<=x<r and b<=y<h:return fn
    def double(self,e):
        if e.y<80 and not self.hit(e.x,e.y):
            self.moving=None;zoom()
        else:self.click(e)
    def hide_hint(self):
        if self.tip_job:shell.after_cancel(self.tip_job)
        self.tip_job=None;self.tipkey=None;self.c.delete('tip');self.c.delete('chrome');self.c.delete('hover');self.hot=None
    def hint(self,e):
        if self.bar is None or self.output_popup is not None:return
        x,y=e.x,e.y-self.bar
        text=''
        if 0<=y<96:
            for xx,name in [(38,'이전 곡  Ctrl+←'),(100,'재생 / 일시 정지  Space'),(162,'다음 곡  Ctrl+→')]:
                if abs(x-xx)<23:text=name
            if y<=55:
                for xx,name in [(426,'남은 곡 섞기'),(382,repeat.get()),(338,'대기열  Ctrl+Q'),(266,'사운드 스튜디오')]:
                    if abs(x-self.w+xx)<20:text=name
                if self.w-236<=x<self.w:text='출력 장치 선택'
            elif abs(x-self.w+218)<18:text='음소거 전환  Ctrl+M'
            elif abs(x-self.w+266)<18:text='동기화 가사'
        elif y<0 and self.width+self.x-50<=x<self.width+self.x and any(yy<=e.y<yy+58 for yy,p,i in self.rowhits):text='곡 메뉴  ·  우클릭'
        if self.hit(e.x,e.y)==self.signal:text='신호 경로'
        if text==self.tipkey:return
        self.tipkey=text;self.c.delete('tip')
        if self.tip_job:shell.after_cancel(self.tip_job)
        def show():
            if not text or text!=self.tipkey:return
            xx=max(90,min(self.w-90,x));yy=e.y-37
            t=self.c.create_text(xx,yy,text=tr(text),fill=WHT,font=('Malgun Gothic',-13),tags='tip')
            a,b,c,d=self.c.bbox(t)
            box=self.c.create_rectangle(a-10,b-6,c+10,d+6,fill='#34343e',outline='#4e4e58',tags='tip')
            self.c.tag_lower(box,t)
        self.tip_job=shell.after(420,show) if text else None
    def hover(self,e):
        self.hint(e)
        self.c.delete('chrome')
        if hasattr(self,'w') and self.w-130<=e.x<self.w-10 and 23<=e.y<63:
            k=int((e.x-self.w+130)//40)
            x=self.w-110+k*40
            self.c.create_rectangle(x-18,26,x+18,60,fill='#b93646' if k==2 else '#33333d',outline='',tags='chrome')
            self.c.create_text(x,43,text=chr(self.controls[k]),font=('Segoe MDL2 Assets',-13),fill='white',tags='chrome')

        f=self.hit(e.x,e.y)
        self.c.configure(cursor='hand2' if f else '')
        if self.hot!=f:
            self.hot=f;self.c.delete('hover')
            if f:
                for xx,yy,right,bottom,fn in reversed(self.targets+self.foot):
                    if fn==f and right-xx>80 and yy>=80 and bottom<=self.bar:
                        self.c.create_line(xx+7,bottom-2,right-7,bottom-2,fill=CORAL,width=2,tags='hover')
                        break
    def click(self,e):
        if self.output_popup is not None:self.dismiss_outputs();return
        self.hide_hint();self.c.focus_set();fn=self.hit(e.x,e.y)
        if e.y<80 and not fn and not shell.attributes('-fullscreen'):
            self.moving=(e.x_root,e.y_root);return
        if fn==close:close();return
        if fn=='graph':
            self.undo_state=self.eq_state()
            for px,py,j in reversed(self.points):
                if (e.x-px)**2+(e.y-py)**2<225:
                    self.focus_band(j);self.dragging='graph';return
            self.drag_eq(e.x,e.y);self.dragging='graph';return
        if fn in ('vol','seek'):self.dragging=fn;self.motion(e)
        elif fn:fn();self.request()
    def motion(self,e):
        if self.moving:
            x,y=self.moving
            if abs(e.x_root-x)+abs(e.y_root-y)>=4:
                self.moving=None
                user.ReleaseCapture()
                user.PostMessageW(wrapper(),0xa1,2,(e.x_root&65535)|((e.y_root&65535)<<16))
            return
        if self.dragging=='graph':self.drag_eq(e.x,e.y);return
        if self.dragging:
            x,w=self.volbox if self.dragging=='vol' else self.seekbox
            v=max(0,min(1,(e.x-x)/w))
            if self.dragging=='vol':
                if actual_bits or volumeSlider['state']=='disabled':return
                volumeSlider.set(v*100);volume(v*100)
            elif duration>0:self.preview=v
            self.footer()
    def drop(self,e):
        self.moving=None
        if self.dragging=='seek' and duration>0:dll.seek(self.preview*duration)
        self.dragging=None
    def notify(self,msg):
        self.notice=tr(msg)
        if self.notice_timer:shell.after_cancel(self.notice_timer)
        self.notice_timer=shell.after(2400,self.dismiss)
        self.request()
    def dismiss(self):
        self.notice_timer=None;self.notice='';self.request()
    def focus_search(self):
        self.box.focus_set()
        self.box.selection_range(0,'end')
        return 'break'
    def back(self):
        if self.history:
            self.page,self.group,self.query,self.scroll=self.history.pop()
        else:self.page,self.group,self.query,self.scroll='홈',None,'',0
        self.c.focus_set()
        self.box.delete(0,'end')
        if self.query:self.box.config(fg=WHT);self.box.insert(0,self.query)
        else:self.placeholder(True)
        self.request()
        return 'break'
    def save_view(self):
        self.history.append((self.page,self.group,self.query,self.scroll))
        self.history=self.history[-16:]
    def results(self):
        terms=self.query.casefold().split()
        return [p for p in self.database if all(t in self.search_key(p) for t in terms)]
    @staticmethod
    @lru_cache(maxsize=50000)
    def search_key(p):
        return (desc(p)+' '+p.name+' '+p.parent.name).casefold()
    def enter_search(self,e=None):
        self.query=self.box.get().strip()
        if self.query:
            ps=self.ordered(self.results())
            if ps:self.play_one(ps[0])
            else:self.notify('일치하는 곡이 없습니다')
        return 'break'
    def ordered(self,ps):
        if self.order=='곡 제목':return sorted(ps,key=lambda p:(tags(p)[0] or p.stem).casefold())
        if self.order=='아티스트':return sorted(ps,key=lambda p:((tags(p)[1] or '힣').casefold(),p.name.casefold()))
        if self.order=='앨범':return sorted(ps,key=lambda p:((tags(p)[2] or p.parent.name).casefold(),p.name.casefold()))
        return ps
    def popup(self,items,px,py,title=''):
        self.dismiss_outputs();self.hide_hint()
        self.menu_items=[(tr(str(label)),fn) for label,fn in items if label]
        if not self.menu_items:return
        self.menu_title=tr(title)
        menu_icons={tr(key):icon for key,icon in [('지금 재생',0xe768),('다음에 재생',0xe893),('대기열 끝에 추가',0xe710),('즐겨찾기에 추가',0xeb51),('즐겨찾기 해제',0xeb52),('파일 경로 복사',0xe8c8),('위로 이동',0xe74a),('아래로 이동',0xe74b),('대기열에서 빼기',0xe738),('음악 파일 선택',0xe8d6),('폴더 추가',0xe710),('폴더 자동 수집',0xe72c)]}
        is_filter=title=='필터'
        self.menu_active=next((i for i,(label,fn) in enumerate(self.menu_items) if label.strip().startswith('✓')),0)
        self.menu_count=min(len(self.menu_items),max(3,min(10,(self.h-142)//42)))
        self.menu_top=max(0,min(len(self.menu_items)-self.menu_count,self.menu_active-2))
        width=min(450,max(244,round(max(font(14,False,True,False).getlength(label) for label,_ in self.menu_items))+82))
        height=self.menu_count*42+18+(39 if self.menu_title else 0)
        left=max(9,min(self.w-width-10,px-shell.winfo_rootx()-20))
        py=py-shell.winfo_rooty()
        top=py+8 if py+height+10<self.bar else py-height-14
        top=max(8,min(self.bar-height-5,top))
        popup=tk.Canvas(shell,bg=INK,bd=0,highlightthickness=0,cursor='hand2')
        self.output_popup=popup
        popup.place(x=left,y=top,width=width,height=height)
        def paint():
            if self.output_popup is not popup:return
            saved=self.im,self.d
            self.menu_surface(left,top,width,height)
            if self.menu_title:
                self.txt(20,23,self.menu_title,13,GREY,True,width-42,raw=True)
                self.d.line((15,41,width-15,41),fill='#42424e')
            for j in range(self.menu_count):
                i=j+self.menu_top;label=self.menu_items[i][0]
                y=9+(39 if self.menu_title else 0)+j*42
                selected=label.strip().startswith('✓')
                if i==self.menu_active:self.rect(8,y,width-16,40,'#403740' if selected else '#383843',9)
                name=label.strip().lstrip('✓').strip()
                indent=22
                if is_filter:
                    coords=[[(0,0),(5,0),(9,-6),(12,-8),(16,-6),(20,0),(26,0)],[(0,-6),(8,-6),(17,3),(26,3)],[(0,3),(8,3),(17,-6),(26,-6)],[(0,-4),(14,-4),(18,-2),(26,8)],[(0,8),(8,-2),(12,-4),(26,-4)],[(0,-3),(8,-3),(13,8),(18,-3),(26,-3)]]
                    self.d.line([(22+a,y+20+b) for a,b in coords[i]],fill=CORAL if selected else GREY,width=2)
                    indent=62
                else:
                    key=name.split('      ')[0]
                    if key in menu_icons:
                        self.ico(30,y+20,menu_icons[key],16,CORAL if i==self.menu_active else GREY)
                        indent=54
                self.txt(indent,y+19,name,14,CORAL if selected else WHT,selected,width-indent-34,raw=True)
                if selected:self.ico(width-29,y+20,0xe73e,15,CORAL)
            if self.menu_count<len(self.menu_items):
                unit=42*self.menu_count/len(self.menu_items)
                self.rect(width-7,round(9+(39 if self.menu_title else 0)+unit*self.menu_top),3,round(unit*self.menu_count),'#888697',1)
            popup.photo=ImageTk.PhotoImage(self.im);popup.delete('all')
            popup.create_image(0,0,image=popup.photo,anchor='nw');self.im,self.d=saved
        def move(d):
            self.menu_active=max(0,min(len(self.menu_items)-1,self.menu_active+d))
            self.menu_top=min(self.menu_active,max(self.menu_top,self.menu_active-self.menu_count+1))
            paint();return 'break'
        def move_pointer(e):
            row=(e.y-9-(39 if self.menu_title else 0))//42
            if not 0<=row<self.menu_count:return False
            if self.menu_active!=row+self.menu_top:
                self.menu_active=row+self.menu_top;paint()
            return True
        def accept(e=None):
            if e is not None and not move_pointer(e):return 'break'
            action=self.menu_items[self.menu_active][1]
            self.dismiss_outputs()
            action();self.request();return 'break'
        popup.bind('<Button-1>',accept);popup.bind('<Motion>',move_pointer)
        popup.bind('<FocusOut>',self.dismiss_outputs);popup.bind('<Escape>',self.dismiss_outputs)
        popup.bind('<MouseWheel>',lambda e:move(-1 if e.delta>0 else 1))
        popup.bind('<Down>',lambda e:move(1));popup.bind('<Up>',lambda e:move(-1))
        popup.bind('<Return>',lambda e:accept())
        paint();popup.focus_set()

    def order_menu(self):
        def change(name):
            self.order=name;self.scroll=0;self.request()
        self.popup([(('✓   ' if n==self.order else '     ')+n,lambda n=n:change(n)) for n in ('추가 순','곡 제목','아티스트','앨범')],shell.winfo_rootx()+self.w-320,shell.winfo_rooty()+134)
    def right(self,e):
        if self.output_popup is not None:self.dismiss_outputs();return
        for yy,p,i in self.rowhits:
            if self.x<=e.x<self.x+self.width and yy<=e.y<yy+58:
                self.track_menu(p,i);break
    def track_menu(self,p,i):
        if self.page=='대기열':
            if i>=len(songs) or songs[i]!=p:return
            items=[('지금 재생',lambda:choose(i))]
            if i>0:items.append(('위로 이동',lambda:self.edit(i,-1)))
            if i+1<len(songs):items.append(('아래로 이동',lambda:self.edit(i,1)))
            if i!=index:items.append(('대기열에서 빼기',lambda:self.edit(i,0)))
        else:
            items=[('지금 재생',lambda:self.play_one(p)),('다음에 재생',lambda:self.enqueue(p,True)),('대기열 끝에 추가',lambda:self.enqueue(p,False))]
        items.extend([('',None),('즐겨찾기 해제' if p in favorites else '즐겨찾기에 추가',lambda:self.like(p)),('파일 경로 복사',lambda:self.copy_path(p))])
        self.popup(items,*shell.winfo_pointerxy(),p.stem)
    def copy_path(self,p):
        shell.clipboard_clear();shell.clipboard_append(str(p));self.notify('클립보드에 복사했습니다')
    def changed(self):
        persist();refresh();queue();self.request()
    def enqueue(self,p,soon):
        if not p.is_file():self.notify('파일을 찾을 수 없습니다');return
        songs.insert(index+1 if soon else len(songs),p)
        self.changed();self.notify('다음 곡으로 추가했습니다' if soon else '대기열 끝에 추가했습니다')
    def play_one(self,p):
        if not p.is_file():self.notify('파일을 찾을 수 없습니다');return
        if index>=0 and songs[index]==p:self.toggle();return
        if p in songs:i=songs.index(p)
        else:
            i=index+1;songs.insert(i,p);persist()
        choose(i)
        if index<0:self.notify(status['text'] if direct.get() or p.suffix.lower()=='.dsf' else title['text'])
    def edit(self,i,direction):
        global index
        j=i+direction
        if not 0<=i<len(songs) or not 0<=j<len(songs):return
        if direction:
            songs[i],songs[j]=songs[j],songs[i]
            if index==j:index=i
            elif index==i:index=j
        elif i!=index:
            songs.pop(i)
            if i<index:index-=1
            self.notify('대기열에서만 제거했습니다')
        self.changed()
    def mute(self):
        if actual_bits or volumeSlider['state']=='disabled':
            self.notify('고정 출력에서는 재생을 일시 정지하세요');return
        value=volumeSlider.get()
        if value:self.restore_volume=value
        target=0 if value else self.restore_volume
        volumeSlider.set(target);volume(target);self.footer()
    def step(self,n):
        if not songs:return
        i=index+n
        if repeat.current()==2:i%=len(songs)
        if 0<=i<len(songs):choose(i)
        elif n<0 and index==0:dll.seek(0)
        else:self.notify('대기열의 마지막 곡입니다')

    def toggle(self):
        if index<0 and not songs and self.database:self.start(self.database[0],self.database)
        elif not songs:self.importer(False)
        else:go.invoke()
    def import_menu(self):
        self.popup([('음악 파일 선택      Ctrl+O',lambda:self.importer(False)),('폴더 추가      Ctrl+Shift+O',lambda:self.importer(True)),('폴더 자동 수집',self.autowatch)],shell.winfo_rootx()+self.w-295,shell.winfo_rooty()+64)
    def importer(self,folder):
        if add(folder):self.nav('홈')
    def start(self,p,paths):
        if p not in paths:return
        if paths!=songs:
            dll.set(7,0);dll.unqueue();songs[:]=paths;persist()
        choose(songs.index(p))
    def credits(self):
        w=tk.Toplevel(shell);w.title('LUMA · Licenses')
        view=tk.Text(w,width=92,height=34,wrap='word',bg=SIDE,fg=WHT,padx=18,pady=16)
        view.pack(expand=True,fill='both')
        view.insert('end',Path(__file__).with_name('Credits.txt').read_text(encoding='utf-8'))
        view.config(state='disabled')
    def config(self):
        app.deiconify();refresh();app.lift();app.focus_force()
    def poll(self):
        state=(index,dll.get(1),title['text'],len(songs),len(favorites),db.total_changes,bypass,wet,loadedIR,active,actual_bits,device.get(),status['text'],repeat.get(),remote is not None)
        if state!=self.last:
            self.last=state;self.request()
        f=(int(dll.get(0)*5),dll.get(1),volumeSlider.get(),index,repeat.get(),len(favorites))
        if self.lastfoot!=f and self.bar is not None and not self.dragging:
            self.lastfoot=f;self.footer()
        if hasattr(self.output_popup,'signal_state'):self.paint_signal(self.output_popup)
        shell.after(160,self.poll)
    def begin(self,w,h,color):
        self.im=Image.new('RGB',(w,h),color);self.d=ImageDraw.Draw(self.im)
    def txt(self,x,y,s,size=14,col=WHT,b=False,limit=0,center=False,sym=False,raw=False):
        s=(str(s) if raw else tr(str(s))).replace('\n',' ').replace('\t',' ')
        f=font(size,b,any(ord(c)>255 for c in s) and not sym,sym)
        if limit and f.getlength(s)>limit:
            n=0;m=len(s)
            while n<m:
                k=(n+m+1)//2
                if f.getlength(s[:k]+'…')>limit:m=k-1
                else:n=k
            s=s[:n]+'…'
        self.d.text((x,y),s,font=f,fill=col,anchor='mm' if center else 'lm')
    def ico(self,x,y,code,sz=18,col=WHT):
        self.txt(x,y,chr(code),sz,col,center=True,sym=True)
    @staticmethod
    @lru_cache(200)
    def rounded_mask(w,h,r):
        mask=Image.new('L',(4*w,4*h))
        ImageDraw.Draw(mask).rounded_rectangle((0,0,4*w-1,4*h-1),r*4,fill=255)
        return mask.resize((w,h),Image.Resampling.LANCZOS)
    def rect(self,x,y,w,h,c,r=10):
        if r and 0<w<=480 and 0<h<=90 and all(isinstance(v,int) for v in (x,y,w,h)):
            self.im.paste(c,(x,y,x+w,y+h),self.rounded_mask(w,h,r))
        else:self.d.rounded_rectangle((x,y,x+w-1,y+h-1),r,fill=c)
    def menu_surface(self,x,y,w,h):
        self.im=self.background.crop((x,y,x+w,y+h))
        self.d=ImageDraw.Draw(self.im)
        self.im.paste('#50505c',(0,0,w,h),self.rounded_mask(w,h,16))
        self.im.paste('#24242d',(1,1,w-1,h-1),self.rounded_mask(w-2,h-2,15))
    def pic(self,img,x,y,w,h,r=8):
        a=ImageOps.fit(img,(w,h),method=Image.Resampling.LANCZOS)
        mask=Image.new('L',(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),r,fill=255)
        self.im.paste(a,(x,y),mask)
    def action(self,x,y,w,h,fn):
        self.areas.append((x,y+self.off,x+w,y+h+self.off,fn))
    def pill(self,x,y,w,label,fn,light=False,icon=None):
        self.rect(x,y,w,38,'#fff7f2' if light else '#303038',19)
        col='#231823' if light else WHT
        if icon:self.ico(x+22,y+19,0xe710 if icon==0xe838 else icon,14,col)
        self.txt(x+w//2+(9 if icon else 0),y+18,label,14,col,True,center=True)
        self.action(x,y,w,38,fn)
    def render(self):
        self.job=None;self.hot=None;self.c.delete('hover');self.hide_hint()
        self.w=max(960,self.c.winfo_width());self.h=max(610,self.c.winfo_height())
        w=self.w;h=self.h-96;self.bar=h
        self.rowhits=[];self.targets=[];self.areas=self.targets;self.off=0
        self.begin(w,h,INK)
        side=202 if w>1100 else 176
        self.side=side
        self.rect(0,0,side,h,SIDE,0)
        self.im.paste(asset('mark.png').resize((32,32)),(24,27),asset('mark.png').resize((32,32)).getchannel('A'))
        self.txt(66,42,'LUMA',23,WHT,True);self.action(20,20,130,50,self.credits)
        for section,yy in [('라이브러리',96),('도구',355)]:self.txt(26,yy,section,12,'#93919f',True)
        for i,(label,code,fn) in enumerate([('홈',0xe80f,None),('아티스트',0xe77b,None),('앨범',0xe93c,None),('모든 곡',0xe8d6,None),('즐겨찾기',0xeb52,None),('최근 재생',0xe81c,None),('사운드',0xe9e9,None),('재생목록',0xe142,None),('설정',0xe713,None)]):
            y=114+i*38+(46 if i>=6 else 0)
            sel=self.page==label
            if sel:self.rect(13,y,side-26,36,'#3b282a',10)
            self.ico(36,y+20,code,17,CORAL if sel else '#b9b6c2')
            self.txt(57,y+19,label,15,CORAL if sel else '#e0dfe6',sel)
            self.action(13,y,side-26,37,fn or (lambda name=label:self.nav(name)))
        if h>=558:
            sel=self.page=='대기열'
            self.rect(13,505,side-26,39,'#3b282a' if sel else '#24242c',10)
            self.ico(36,529,0xe142,17,CORAL)
            self.txt(57,528,'대기열',15,WHT,True)
            self.txt(side-40,529,str(len(songs)),13,CORAL,True,center=True)
            self.action(13,505,side-26,39,lambda:self.nav('대기열'))
        if h>=640:
            self.d.line((22,h-83,side-22,h-83),fill='#33323b')
            self.ico(34,h-45,0xe767,17,CORAL)
            self.txt(53,h-56,'오디오 출력',12,GREY)
            self.txt(53,h-34,source if active else '장치 선택',13,WHT,True,side-81)
            self.ico(side-23,h-44,0xe70d,11,GREY)
            self.action(12,h-80,side-24,76,lambda:self.output_list('side'))
        if self.db_version!=db.total_changes:
            self.database=[Path(p) for p, in db.execute('SELECT path FROM tracks ORDER BY rowid DESC')]
            self.db_version=db.total_changes
        x=side+34;width=w-x-34
        self.x=x;self.width=width
        self.rect(x,24,316,38,'#23232b',19);self.ico(x+21,43,0xe721,15,GREY)
        self.box.place(x=x+39,y=30,width=230,height=26)
        if self.query:
            self.ico(x+290,43,0xe711,13,GREY);self.action(x+270,24,42,38,self.back)
        else:self.txt(x+287,43,'Ctrl F',11,GREY,center=True)
        self.action(x,24,266,38,self.focus_search)
        if self.history:
            self.ico(x+343,43,0xe72b,16,WHT);self.action(x+322,24,42,38,self.back)
        if w>=1070:
            self.d.ellipse((w-442,40,w-436,46),fill='#69dabb' if active else CORAL)
            self.action(w-449,23,161,40,self.signal);self.txt(w-428,42,('WASAPI   ·   '+('%g'%(dll.get(6)/1000))+' kHz') if active else '출력 연결 확인',13,GREY,True,142)
        if w>=1150:
            self.txt(w-483,42,'EN' if i18n.lang=='ko' else '한국어',13,GREY,True,center=True)
            self.action(w-513,23,60,40,lambda:select_language('en' if i18n.lang=='ko' else 'ko'))
        self.pill(w-276,24,124,'음악 추가',self.import_menu,False,0xe710)
        self.controls=(0xe921,0xe923 if user.IsZoomed(wrapper()) else 0xe922,0xe8bb)
        for k,fn in enumerate((shell.iconify,zoom,close)):
            self.ico(w-110+k*40,43,self.controls[k],12,'#d6d5df')
            self.action(w-130+k*40,23,40,40,fn)
        y=86;self.scrollmax=0
        if self.page=='홈':self.home(x,y,width,h)
        elif self.page=='고급 오디오':self.more_audio(x,y,width,h)
        elif self.page=='설정':self.settings(x,y,width,h)
        elif self.page=='사운드':self.sound(x,y,width,h)
        elif self.page=='아티스트' and not self.group:self.artists(x,y,width,h)
        elif self.page=='앨범' and not self.group:self.albums(x,y,width,h)
        elif self.page=='재생목록':self.playlists(x,y,width,h)
        else:
            paths=self.database
            if self.group:paths=self.group[1]
            elif self.page=='검색':paths=self.results()
            elif self.page=='최근 재생':paths=self.recent()
            elif self.page=='즐겨찾기':paths=[p for p in paths if p in favorites]
            elif self.page=='대기열':paths=songs[:]
            sortable=self.page in ('검색','모든 곡','즐겨찾기')
            if sortable:paths=self.ordered(paths)
            self.txt(x,y+21,self.group[0] if self.group else self.page,27,WHT,True,width-324,raw=bool(self.group))
            self.txt(x,y+54,f'{len(paths):,}곡',13,GREY,True)
            if paths:
                if sortable:self.pill(x+width-276,y+6,118,self.order+'  ˅',self.order_menu)
                if self.page=='대기열':
                    self.pill(x+width-280,y+6,120,'목록 저장',save_list)
                    self.pill(x+width-143,y+6,143,'현재 곡 찾기',self.locate,True)
                else:self.pill(x+width-143,y+6,143,'전체 재생',lambda:self.start(paths[0],paths),True,0xe768)
                self.txt(x+70,y+54,'제목 / 아티스트',12,GREY,True)
                self.txt(x+width//2,y+54,'앨범',12,GREY,True)
                self.txt(x+width-165,y+54,'포맷',12,GREY,True)
                self.d.line((x,y+73,x+width,y+73),fill='#35353f')
            self.rows(paths,x,y+82,width,h)
        if self.notice:
            tw=min(width-20,round(font(14,True,True,False).getlength(self.notice))+54)
            self.rect((w-tw)//2,h-61,tw,42,'#f8e8db',20)
            self.txt(w//2,h-41,self.notice,14,INK,True,tw-24,True)
        self.background=self.im
        self.mainpic=ImageTk.PhotoImage(self.im);self.c.delete('base')
        self.c.create_image(0,0,image=self.mainpic,anchor='nw',tags='base')
        self.footer()
    def recent(self):
        return [Path(p) for p, in db.execute('SELECT path FROM tracks WHERE last>0 ORDER BY last DESC LIMIT 300')]
    def switch_view(self,name):
        self.module=name;self.scroll=0;self.request()
    def home_edit(self):
        self.editing=not self.editing;self.scroll=0;self.request()
    def arrange(self,name,step):
        i=self.widgets.index(name);j=i+step
        if not step:
            if name in self.hidden:self.hidden.remove(name)
            else:self.hidden.add(name)
        elif 0<=j<len(self.widgets):self.widgets[i],self.widgets[j]=self.widgets[j],name
        self.request()
    def page_activity(self,d):
        self.tile_start=max(0,self.tile_start+d);self.request()
    def activity(self,mode):
        self.activity_mode=mode;self.tile_start=0;self.request()
    def home(self,x,y,w,h):
        import math
        self.txt(x,y+20,'홈',30,WHT,True)
        self.pill(x+w-132,y+1,132,'편집 완료' if self.editing else '위젯 편집',self.home_edit,self.editing,0xe70f)
        if self.editing:
            for i,name in enumerate(self.widgets):
                top=y+67+i*66
                self.rect(x,top,w,55,'#212128',11)
                self.txt(x+22,top+26,name,16,GREY if name in self.hidden else WHT,True)
                for n,delta in enumerate([-1,1]):
                    xx=x+w-204+44*n
                    if 0<=i+delta<len(self.widgets):
                        self.ico(xx,top+27,0xe74a if delta<0 else 0xe74b,15)
                        self.action(xx-20,top+4,40,46,lambda name=name,d=delta:self.arrange(name,d))
                self.pill(x+w-104,top+8,90,'숨김' if name in self.hidden else '표시',lambda name=name:self.arrange(name,0),name not in self.hidden)
            self.txt(x,y+354,'화살표로 순서를 바꾸세요. 편집한 구성은 앱을 종료할 때 저장됩니다.',13,GREY)
            return
        if not self.collections or self.collections[0]!=self.db_version:
            groups={};artists={}
            for p in self.database:
                t,ar,al,genre,yr=tags(p)
                groups.setdefault((al or p.parent.name,p.parent),[]).append(p)
                if ar:artists.setdefault(ar,[]).append(p)
            self.collections=(self.db_version,groups,artists)
        _,groups,artists=self.collections
        recent=self.recent()
        visible=[n for n in self.widgets if n not in self.hidden]
        if not visible:
            self.txt(x,y+111,'위젯 편집에서 홈에 표시할 항목을 선택하세요.',16,GREY);return
        # Render one clipped scroll region, keeping the top navigation fixed.
        cols=max(4,min(8,(w+20)//166));gap=18
        n=min(212,(w-(cols-1)*gap)//cols)
        heights={'내 라이브러리':99,'최근 활동':(n+133 if self.database else 230),'자주 듣는 곡':(244 if recent else 112),'바로가기':168}
        total=sum(heights[k] for k in visible)
        start=y+58;avail=h-start;self.scrollmax=max(0,total-avail);self.scroll=min(self.scroll,self.scrollmax)
        old,draw,areas=self.im,self.d,self.areas;self.begin(w,max(total,avail),INK);self.areas=[]
        top=0
        for name in visible:
            if name=='내 라이브러리':
                for i,(lbl,amount,pg,code) in enumerate([('아티스트',len(artists),'아티스트',0xe77b),('앨범',len(groups),'앨범',0xe93c),('곡',len(self.database),'모든 곡',0xe8d6),('즐겨찾기',len(favorites),'즐겨찾기',0xeb52)]):
                    xx=i*w//4
                    if i:self.d.line((xx,top+12,xx,top+60),fill='#33333d')
                    self.ico(xx+32,top+35,code,24,CORAL)
                    self.txt(xx+62,top+20,f'{amount:,}',23,WHT,True,w//4-66)
                    self.txt(xx+63,top+49,lbl,13,GREY)
                    self.action(xx,top,w//4,70,lambda pg=pg:self.nav(pg))
                self.d.line((0,top+79,w,top+79),fill='#30303a')
            elif name=='최근 활동':
                self.txt(0,top+20,name,22,WHT,True)
                for i,label in enumerate(['재생한 음악','새로 추가']):
                    xx=185+i*108;on=self.activity_mode==i
                    self.txt(xx,top+20,label,14,CORAL if on else GREY,True)
                    if on:self.rect(xx,top+39,76 if not i else 62,2,CORAL,1)
                    self.action(xx-5,top,100,46,lambda i=i:self.activity(i))
                added=self.activity_mode==1
                tiles=list(groups.items()) if added else recent
                self.tile_start=min(self.tile_start,max(0,len(tiles)-cols))
                if not tiles:
                    ty=top+55
                    bgpanel=Image.new('RGB',(w,146));dr=ImageDraw.Draw(bgpanel)
                    for j in range(w):
                        t=(j/w)**1.5;dr.line((j,0,j,146),fill=(int(48+116*t),int(32+35*t),int(49+30*t)))
                    obj=asset('hero.png').resize((350,267),Image.Resampling.LANCZOS)
                    bgpanel.paste(obj,(w-372,-32),obj);self.pic(bgpanel,0,ty,w,146,14)
                    self.txt(25,ty+38,'첫 앨범을 추가해 보세요' if not self.database else '첫 곡을 골라 보세요',21,WHT,True)
                    self.pill(25,ty+78,137,'폴더 추가' if not self.database else '앨범 보기',lambda:self.importer(True) if not self.database else self.nav('앨범'),True,0xe710 if not self.database else 0xe93c)
                else:
                    self.txt(w-165,top+19,'모두 보기',14,GREY,True)
                    self.action(w-175,top,83,40,lambda:self.nav('앨범' if added else '최근 재생'))
                    for i,delta in enumerate((-cols,cols)):
                        xx=w-62+42*i
                        ok=self.tile_start>0 if not i else self.tile_start+cols<len(tiles)
                        self.ico(xx,top+20,0xe76b if not i else 0xe76c,15,WHT if ok else '#53535f')
                        if ok:self.action(xx-18,top,36,40,lambda d=delta:self.page_activity(d))
                    for i,item in enumerate(tiles[self.tile_start:self.tile_start+cols]):
                        xx=round(i*(w-n)/(cols-1));ty=top+58
                        if added:
                            (label,_),ps=item;p=ps[0]
                            fn=lambda name=label,ps=ps:self.nav('앨범',(name,list(reversed(ps))))
                        else:
                            p=item;label=tags(p)[0] or p.stem;fn=lambda p=p:self.play_one(p)
                        self.pic(thumb(p,n),xx,ty,n,n,7)
                        self.d.ellipse((xx+n-43,ty+n-43,xx+n-9,ty+n-9),fill='#16161c')
                        self.ico(xx+n-26,ty+n-26,0xe769 if index>=0 and p==songs[index] and dll.get(1) else 0xe768,14)
                        self.txt(xx,ty+n+19,label,15,WHT,True,n,raw=True)
                        self.txt(xx,ty+n+41,tags(p)[1] or (f'{len(ps)}곡' if added else p.parent.name),13,GREY,False,n,raw=bool(tags(p)[1]))
                        self.action(xx,ty,n,n+53,fn)
                        if added:self.action(xx+n-48,ty+n-48,48,48,lambda ps=ps:self.start(ps[-1],list(reversed(ps))))
            elif name=='자주 듣는 곡':
                self.txt(0,top+20,name,21,WHT,True)
                best=list(db.execute('SELECT path,plays FROM tracks WHERE plays>0 ORDER BY plays DESC,last DESC LIMIT 6'))
                if not best:self.txt(0,top+62,'음악을 재생하면 여기에 자주 듣는 곡이 모입니다.',14,GREY)
                for i,(path,plays) in enumerate(best):
                    p=Path(path);xx=(i%2)*(w//2+8);yy=top+50+(i//2)*57;cw=w//2-18
                    self.pic(thumb(p,44),xx,yy,44,44,6)
                    self.txt(xx+55,yy+10,tags(p)[0] or p.stem,14,WHT,True,cw-124,raw=True)
                    self.txt(xx+55,yy+32,tags(p)[1] or p.parent.name,12,GREY,False,cw-124,raw=True)
                    self.txt(xx+cw-44,yy+22,f'{plays}회',13,GREY)
                    self.action(xx,yy,cw,47,lambda p=p:self.play_one(p))
            else:
                self.txt(0,top+20,name,21,WHT,True);cw=(w-32)//3
                for i,(lbl,fn) in enumerate([('음악 추가',self.import_menu),('재생목록',lambda:self.nav('재생목록')),('사운드 스튜디오',lambda:self.nav('사운드'))]):
                    xx=i*(cw+16);yy=top+49
                    self.pic(asset(str(i)+'.png'),xx,yy,cw,92,11)
                    self.txt(xx+17,yy+26,lbl,16,WHT,True);self.ico(xx+24,yy+66,0xe72a,15)
                    self.action(xx,yy,cw,92,fn)
            top+=heights[name]
        old.paste(self.im.crop((0,self.scroll,w,self.scroll+avail)),(x,start))
        for l,t,r,b,fn in self.areas:
            t=max(start,start+t-self.scroll);b=min(h,start+b-self.scroll)
            if b>t:areas.append((x+l,t,x+r,b,fn))
        self.im,self.d,self.areas=old,draw,areas
        if self.scrollmax:
            self.rect(x+w+14,start+int((avail-50)*self.scroll/self.scrollmax),3,48,'#52525e',1)
    def artists(self,x,y,w,h):
        groups={}
        for p in self.database:
            artist=tags(p)[1]
            if artist:groups.setdefault(artist,[]).append(p)
        self.txt(x,y+23,'아티스트',28,WHT,True)
        if not groups:self.txt(x,y+90,'아티스트 태그가 있는 곡을 추가하면 여기에 표시됩니다.',15,GREY)
        cols=max(3,w//196);height=90
        self.scrollmax=max(0,((len(groups)+cols-1)//cols)*height-(h-y-76))
        self.scroll=min(self.scroll,self.scrollmax)
        for i,(name,ps) in enumerate(sorted(groups.items())):
            xx=x+i%cols*(w//cols);yy=y+72+i//cols*height-self.scroll
            if yy<y+66 or yy+60>h:continue
            self.pic(thumb(ps[0],58),xx,yy,58,58,29)
            self.txt(xx+69,yy+16,name,15,WHT,True,w//cols-80,raw=True)
            self.txt(xx+69,yy+40,f'{len(ps)}곡',13,GREY)
            self.action(xx,yy,w//cols,60,lambda n=name,ps=ps:self.nav('아티스트',(n,ps)))

    def autowatch(self):
        before=set(watchdirs);watch()
        if set(watchdirs)!=before:
            folder=Path(watchdirs[-1]);songs.extend(p for p in folder.rglob('*') if p.suffix.lower() in extensions and p.is_file() and p not in self.database)
            remember();refresh();queue()
            self.nav('앨범')
    def locate(self):
        if index<0:self.notify('재생 중인 곡이 없습니다');return
        self.scroll=max(0,index-1)*64;self.request()
    def rows(self,paths,x,y,w,h):
        if not paths:
            self.txt(x,y+35,'검색 결과가 없습니다. 다른 검색어를 입력해 보세요.' if self.page=='검색' else '표시할 곡이 없습니다.',16,GREY)
            if self.page!='검색':self.pill(x,y+72,132,'음악 추가',lambda:self.importer(False),True,0xe710)
            return
        self.scrollmax=max(0,(len(paths)-max(1,(h-y)//64))*64)
        self.scroll=min(self.scroll,self.scrollmax)
        for i in range(self.scroll//64,len(paths)):
            p=paths[i];yy=y+i*64-self.scroll
            if yy<y:continue
            if yy+53>h:break
            self.rowhits.append((yy,p,i))
            on=index>=0 and (i==index if self.page=='대기열' else p==songs[index])
            if on:self.rect(x,yy,w,58,'#272129',10)
            self.pic(thumb(p,44),x+9,yy+7,44,44,6)
            t,ar,al,g,yr=tags(p)
            self.txt(x+69,yy+16,t or p.stem,15,CORAL if on else WHT,True,w//2-85,raw=True)
            self.txt(x+69,yy+39,ar or p.parent.name,12,GREY,False,w//2-85,raw=True)
            self.txt(x+w//2,yy+28,al or '—',13,GREY,False,w//2-184,raw=True)
            self.txt(x+w-165,yy+28,p.suffix[1:].upper(),12,GREY,True)
            self.ico(x+w-72,yy+29,0xeb51 if p not in favorites else 0xeb52,17,CORAL if p in favorites else GREY)
            self.txt(x+w-25,yy+24,'•••',13,GREY,True,center=True)
            self.action(x,yy,w-94,58,lambda p=p,i=i:choose(i) if self.page=='대기열' else self.start(p,paths) if not songs and self.page!='검색' else self.play_one(p))
            self.action(x+w-94,yy,44,58,lambda p=p:self.like(p))
            self.action(x+w-50,yy,50,58,lambda p=p,i=i:self.track_menu(p,i))
        if self.scrollmax:
            self.rect(x+w+13,y+int((h-y-45)*self.scroll/self.scrollmax),3,40,'#494752',1)
    def like(self,p):
        favorites.symmetric_difference_update({p})
        db.execute('UPDATE tracks SET fav=? WHERE path=?',(int(p in favorites),str(p)));db.commit();refresh()
    def settings(self,x,y,w,h):
        self.rect(x+138,y+4,183,36,'#25252f',18)
        for j,(code,label) in enumerate((('ko','한국어'),('en','English'))):
            xx=x+140+90*j
            if i18n.lang==code:self.rect(xx,y+6,89,32,'#514048',16)
            self.txt(xx+44,y+21,label,14,WHT if i18n.lang==code else GREY,True,center=True)
            self.action(xx,y+4,90,36,lambda c=code:select_language(c))
        self.txt(x,y+22,'설정',28,WHT,True)
        self.pill(x+w-150,y+4,150,'고급 오디오',lambda:self.nav('고급 오디오'),False,0xe9e9)
        self.txt(x,y+72,'오디오 출력',16,WHT,True)
        self.rect(x,y+95,w,61,'#24242e',13)
        self.ico(x+28,y+126,0xe767,19,CORAL)
        self.txt(x+57,y+125,device.get(),15,WHT,True,w-120)
        self.ico(x+w-30,y+126,0xe70d,16)
        self.action(x,y+95,w,61,self.devices)
        for i,(name,v) in enumerate([('WASAPI 독점 모드',exclusive),('원본 샘플레이트 사용',auto),('멀티채널 출력',multi)]):
            yy=y+188+i*49
            self.txt(x+6,yy,name,15,WHT,True)
            self.rect(x+w-56,yy-12,46,25,CORAL if v.get() else '#414148',13)
            a=x+w-(23 if v.get() else 44)
            self.d.ellipse((a-9,yy-9,a+9,yy+9),fill=WHT)
            self.action(x,yy-23,w,46,lambda v=v:v.set(not v.get()))
            self.d.line((x,yy+24,x+w,yy+24),fill='#2d2d37')
        self.pill(x,y+331,128,'장치 검색',scan)
        self.pill(x+142,y+331,128,'지원 형식',showformats)
        self.pill(x+w-134,y+331,134,'변경 적용',apply,True)
        self.txt(x,y+398,status['text'],13,GREY,False,w)
        if h>y+475:
            self.pill(x,y+427,135,'미니 플레이어',mini)
            self.pill(x+146,y+427,135,'라이브러리 백업',backup)
            self.pill(x+292,y+427,135,'라이선스',self.credits)
    def dismiss_outputs(self,*args):
        if self.output_popup is not None:
            self.output_popup.destroy();self.output_popup=None
            if not args or getattr(args[0],'type',None)!=tk.EventType.FocusOut:self.c.focus_set()
            return 'break'
    def output_list(self,where='bottom'):
        if self.output_popup is not None:
            self.dismiss_outputs();return
        self.hide_hint()
        if not scan():
            self.notify('출력 장치 목록을 읽을 수 없습니다');return
        self.output_where=where
        self.output_popup=tk.Canvas(shell,bg='#282832',highlightthickness=0,bd=0,takefocus=True)
        w=self.output_popup
        self.output_cursor=output_ids.index(current_id) if current_id in output_ids else 0
        self.output_scroll=0
        w.bind('<Escape>',self.dismiss_outputs)
        w.bind('<FocusOut>',self.dismiss_outputs)
        w.bind('<Button-1>',self.output_click)
        w.bind('<Motion>',self.output_hover)
        w.bind('<Up>',lambda e:self.output_key(-1))
        w.bind('<Down>',lambda e:self.output_key(1))
        w.bind('<Return>',lambda e:self.output_select(self.output_cursor))
        w.bind('<MouseWheel>',lambda e:self.output_key(-1 if e.delta>0 else 1))
        self.paint_outputs()
        w.focus_set()
    def output_key(self,d):
        self.output_cursor=max(0,min(len(output_ids)-1,self.output_cursor+d))
        self.paint_outputs()
        return 'break'
    def paint_outputs(self):
        popup=self.output_popup
        if popup is None:return
        names=list(device['values'])
        width=388
        rows=min(len(names),max(1,(self.bar-121)//54))
        height=112+rows*54
        self.output_rows=rows
        self.output_scroll=min(max(0,len(names)-rows),max(0,min(self.output_cursor,max(self.output_scroll,self.output_cursor-rows+1))))
        x=self.w-width-15 if self.output_where=='bottom' else 14
        y=self.bar-height-8
        popup.place(x=x,y=y,width=width,height=height)
        saved=self.im,self.d
        self.menu_surface(x,y,width,height)
        self.txt(19,26,'오디오 출력',17,WHT,True)
        self.txt(148,26,str(len(names)),13,GREY,True)
        self.ico(width-71,27,0xe72c,15,GREY)
        self.ico(width-27,27,0xe8bb,13,GREY)
        self.d.line((14,52,width-14,52),fill='#393942')
        for rowno in range(rows):
            i=rowno+self.output_scroll
            yy=56+rowno*54
            checked=active and current_id==output_ids[i]
            if checked or i==self.output_cursor:
                self.rect(8,yy,width-16,51,'#473136' if checked else '#373742',9)
            name=names[i]
            # Keep the Windows endpoint name intact, moving the driver to a subtitle.
            label,driver=name,''
            match=re.fullmatch(r'(.+?)\s*\((.+)\)',name)
            if match and not match[2].isdigit():label,driver=match.groups()
            key=name.casefold()
            icon=0xe7f4 if not i or 'display' in key or 'nvidia' in key or 'hdmi' in key else 0xe7f6 if 'head' in key or '헤드' in key else 0xe702 if 'bluetooth' in key else 0xe767
            self.rect(17,yy+8,36,36,'#604039' if checked else '#353540',10)
            self.ico(35,yy+26,icon,17,CORAL if checked else '#c8c7d4')
            self.txt(65,yy+15,label if not checked else name,14,CORAL if checked else WHT,True,width-112,raw=i>0)
            note=('현재 사용 중  ·  '+('독점' if actual_ex else '공유')+f'  ·  {dll.get(6)/1000:g} kHz') if checked else ('시스템 기본 장치' if i==0 else 'WASAPI')
            if not checked and driver:note=driver
            self.txt(65,yy+36,note,12,'#c3bdc9' if checked else GREY,False,width-114,raw=bool(driver and not checked))
            if checked:self.ico(width-31,yy+26,0xe73e,17,CORAL)
            if i==self.output_cursor and not checked:self.ico(width-31,yy+26,0xe72a,14,WHT)
        if len(names)>rows:
            self.rect(width-6,56+int(54*rows*self.output_scroll/len(names)),2,int(54*rows*rows/len(names)),'#9898a5',1)
        self.d.line((15,height-52,width-15,height-52),fill='#41414b')
        self.ico(28,height-26,0xe713,16,GREY)
        self.txt(51,height-27,'출력 상세 설정',14,WHT,True)
        self.ico(width-28,height-26,0xe76c,13,GREY)
        popup.photo=ImageTk.PhotoImage(self.im)
        popup.delete('all');popup.create_image(0,0,anchor='nw',image=popup.photo)
        self.im,self.d=saved
    def output_hover(self,e):
        if not self.output_popup:return
        rowno=(e.y-56)//54
        if 0<=rowno<self.output_rows and self.output_cursor!=rowno+self.output_scroll:
            self.output_cursor=self.output_scroll+rowno
            self.paint_outputs()
        self.output_popup.config(cursor='hand2' if e.y>=56 or e.x>296 else '')
    def output_click(self,e):
        if e.y<56:
            if e.x>=339:self.dismiss_outputs()
            elif e.x>=294:
                self.dismiss_outputs();self.output_list(self.output_where)
            return
        r=(e.y-56)//54
        if r>=self.output_rows:
            self.dismiss_outputs();self.nav('설정')
        else:self.output_select(r+self.output_scroll)
    def output_select(self,i):
        self.dismiss_outputs()
        if not 0<=i<len(output_ids):return
        if active and current_id==output_ids[i]:return
        if actual_bits or direct.get():
            self.notify('안전한 출력 전환을 위해 먼저 Direct를 해제하세요');return
        if volumeSlider['state']=='disabled' and not messagebox.askyesno(tr('고정 볼륨'),tr('새 장치에 100% 볼륨으로 출력됩니다. 앰프를 낮췄나요?'),parent=shell):return
        self.notify(switch_endpoint(i))

    def devices(self):
        scan()
        def pick(i):
            device.current(i);profile();self.request()
        items=[(('✓   ' if i==device.current() else '')+tr(n),lambda i=i:pick(i)) for i,n in enumerate(device['values'])]
        self.popup(items,shell.winfo_rootx()+self.x+20,shell.winfo_rooty()+235,'출력 장치 선택')
    def albums(self,x,y,w,h):
        groups={}
        for p in self.database:
            name=tags(p)[2] or p.parent.name
            groups.setdefault((name,p.parent),[]).append(p)
        self.txt(x,y+25,'앨범',29,WHT,True)
        y+=64
        if not groups:self.txt(x,y+38,'음악을 추가하면 앨범이 여기에 나타납니다.',15,GREY)
        cols=max(3,w//190);n=(w-18*(cols-1))//cols
        step=n+73;self.scrollmax=max(0,((len(groups)+cols-1)//cols-1)*step)
        row=min(self.scrollmax,self.scroll)//step
        for i,((name,folder),ps) in enumerate(groups.items()):
            xx=x+(i%cols)*(n+18);yy=y+(i//cols-row)*step
            if yy<y:continue
            if yy>=h:break
            self.pic(thumb(ps[0],n),xx,yy,n,n,12)
            self.txt(xx,yy+n+20,name,15,WHT,True,n,raw=True);self.txt(xx,yy+n+42,tags(ps[0])[1] or f'{len(ps)}곡',13,GREY,False,n,raw=bool(tags(ps[0])[1]))
            self.action(xx,yy,n,n+50,lambda name=name,ps=ps:self.nav('앨범',(name,list(reversed(ps)))))
    def playlists(self,x,y,w,h):
        self.txt(x,y+26,'재생목록',28,WHT,True)
        self.pill(x+w-177,y+5,177,'현재 대기열 저장',save_list,True)
        names=[n for n, in db.execute("SELECT name FROM lists WHERE name!='@queue' ORDER BY name")]
        self.scrollmax=max(0,(len(names)+1-max(1,(h-y-70)//60))*60)
        for i,name in enumerate(['대기열']+names):
            yy=y+70+i*60-self.scroll
            if yy<y+60 or yy>=h:continue
            self.rect(x,yy,w,52,'#202027')
            self.txt(x+19,yy+25,name,15,WHT,True,w-68,raw=i>0);self.ico(x+w-24,yy+26,0xe76c,14,GREY)
            self.action(x,yy,w,52,lambda n=name,i=i:self.openlist(n,i))
    def openlist(self,n,i):
        if i:
            result=db.execute('SELECT items FROM lists WHERE name=?',(n,)).fetchone()
            if result:self.nav('목록 보기',(n,list(map(Path,json.loads(result[0])))))
        else:self.nav('대기열')
    kinds=['Peak','Low shelf','High shelf','Low pass','High pass','Notch']
    def picker_menu(self,options,fn,selected=None,label=''):
        self.popup([(('✓   ' if selected==i else '')+str(n),lambda i=i:fn(i)) for i,n in enumerate(options)],*shell.winfo_pointerxy(),label)
    def number(self,label,current,lo,hi,fn):
        win=tk.Toplevel(shell);win.title(tr(label));win.transient(shell);win.configure(bg=SIDE)
        win.geometry(f'330x168+{shell.winfo_rootx()+self.w//2-165}+{shell.winfo_rooty()+self.h//2-84}')
        text(win,f'{tr(label)}    ·    {lo:g} ~ {hi:g}',11,GREY)
        ent=tk.Entry(win,font=('Segoe UI',16),bg=INK,fg=WHT,bd=0,insertbackground=CORAL)
        ent.pack(fill='x',padx=15,pady=10,ipady=5);ent.insert(0,f'{current:g}');ent.select_range(0,'end')
        def submit(*args):
            try:
                v=float(ent.get())
                if not lo<=v<=hi:raise ValueError()
            except ValueError:ent.config(bg='#622f38');return
            fn(v);win.destroy();self.request()
        win.bind('<Return>',submit);win.bind('<Escape>',lambda e:win.destroy())
        r=row(win);button(r,'적용',submit,True);button(r,'취소',win.destroy)
        win.grab_set();ent.focus_set()
    def field(self,x,y,w,label,value,fn):
        self.rect(x,y,w,61,'#25252f',10)
        self.txt(x+12,y+15,label,12,GREY,True,w-20)
        self.txt(x+12,y+39,str(value),15,WHT,True,w-18)
        self.action(x,y,w,61,fn)
    def eq_state(self):
        return ([list(b) for b in bands],sliders[0].get())
    def apply_eq_state(self,state):
        saved,pre=state
        for j,b in enumerate(saved):
            bands[j]=list(b);dll.bandConfig(j,*b)
            if j<5:
                sliders[j+1].set(b[1]);labels[j+1].config(text=f'{b[0]:g} Hz')
        self.preamp(pre);self.request()
    def compare_eq(self):
        # Duplicate A on first use so the initial switch never raises output.
        state=self.eq_state()
        self.apply_eq_state(self.alternate or state)
        self.alternate=state;self.eq_slot='B' if self.eq_slot=='A' else 'A'
        self.undo_state=None
        self.notify(f'EQ {self.eq_slot}  ·  밴드와 프리앰프 비교')
    def undo_eq(self):
        if self.undo_state is None:return
        old=self.eq_state()
        self.apply_eq_state(self.undo_state);self.undo_state=old
    def clear_eq(self):
        if messagebox.askyesno(tr('EQ 초기화'),tr('모든 밴드를 평탄하게 바꿀까요? 프리앰프는 유지합니다.'),parent=shell):
            self.undo_state=self.eq_state()
            for j,b in enumerate(bands):
                b[1]=0;b[2]=1;b[3]=-1;b[4]=0;dll.bandConfig(j,*b)
                if j<5:sliders[j+1].set(0)
            self.request()

    def eq_change(self,**kwargs):
        if self.dragging!='graph':self.undo_state=self.eq_state()
        i=self.band_id;b=list(bands[i])
        for key,val in kwargs.items():b[['hz','db','q','ch','kind'].index(key)]=val
        b[1]=round(b[1],1)
        if dll.bandConfig(i,*b):
            bands[i]=b
            if i<5:
                sliders[i+1].set(b[1]);labels[i+1].config(text=f'{b[0]:g} Hz')
        self.request()
    def focus_band(self,i):
        self.band_id=i
        if bands[i][3]>=0:self.curve_ch=bands[i][3]
        self.request()
    def drag_eq(self,x,y):
        l,t,width,height,maximum=self.graph
        freq=round(20*(maximum/20)**min(1,max(0,(x-l)/width)),1)
        db=round(max(-12,min(12,12-24*(y-t)/height)),1)
        self.eq_change(hz=freq,db=db if bands[self.band_id][4]<3 else 0)
    def draw_eq(self,x,y,w,h):
        import math
        self.curve_ch=min(channels-1,self.curve_ch)
        i=self.band_id;hz,gain,q,ch,k=bands[i]
        gh=min(330,max(125,h-y-240));maxhz=min(20000,rate*.49)
        self.rect(x,y,w,gh,'#1d1d27',14)
        left=x+44;top=y+20;gw=w-71;span=gh-50
        self.graph=(left,top,gw,span,maxhz)
        def xx(hz):return left+round(gw*math.log(max(20,min(maxhz,hz))/20)/math.log(maxhz/20))
        def yy(v):return top+round((12-max(-12,min(12,v)))*span/24)
        for dbv in [-12,-6,0,6,12]:
            py=yy(dbv);self.txt(x+20,py,str(dbv),11,GREY,center=True)
            self.d.line((left,py,left+gw,py),fill='#535163' if not dbv else '#34343f')
        for hzmark in (20,50,100,200,500,1000,2000,5000,10000,20000):
            if hzmark>maxhz:break
            px=xx(hzmark)
            self.d.line((px,top,px,top+span),fill='#363642')
            self.txt(px,top+span+15,str(hzmark) if hzmark<1000 else str(hzmark//1000)+'k',11,GREY,center=True)
        response=(ct.c_double*(gw+1))()
        dll.eqCurve(self.curve_ch,gw+1,response)
        curve=Image.new('L',(3*(gw+1),3*(span+1)))
        cd=ImageDraw.Draw(curve)
        cd.line([(j*3,round((12-max(-12,min(12,val)))*span/8)) for j,val in enumerate(response)],fill=255,width=8)
        self.im.paste(CORAL,(left,top,left+gw+1,top+span+1),curve.resize((gw+1,span+1),Image.Resampling.LANCZOS))
        self.points=[]
        for j in [n for n in range(32) if n!=i]+[i]:
            f,g,_,c,kind=bands[j]
            if j!=i and ((g==0 and kind<3 and j>=5) or c not in (-1,self.curve_ch)):continue
            px,py=xx(f),yy(g if kind<3 else 0);a=11 if j==i else 8
            self.d.ellipse((px-a,py-a,px+a,py+a),fill=CORAL if i==j else '#514553',outline=WHT if i==j else '#ac8784')
            self.txt(px,py,str(j+1),11 if j==i else 10,WHT,True,center=True)
            self.points.append((px,py,j))
        self.action(left-12,top-12,gw+24,span+24,'graph')
        y+=gh+9
        self.txt(x,y+12,'프리앰프 + EQ   ·   설정 응답',12,GREY,True)
        self.txt(x+199,y+12,f'최대 {max(response):+.1f} dB',13,CORAL if max(response)>.1 else GREY,True)
        self.txt(x+w-162,y+12,f'표시 채널   {self.curve_ch+1}',13,WHT,True)
        self.ico(x+w-54,y+13,0xe70d,11,GREY)
        self.action(x+w-177,y,177,28,lambda:self.picker_menu(range(1,channels+1),lambda n:setattr(self,'curve_ch',n),self.curve_ch,'채널 설정'))
        y+=36
        fields=[('밴드',f'{i+1} / 32',lambda:self.picker_menu([f'{n+1:02}    {b[0]:g} Hz    {b[1]:+g} dB' for n,b in enumerate(bands)],self.focus_band,i,'밴드')),
                ('필터',self.kinds[k],lambda:self.picker_menu(self.kinds,lambda n:self.eq_change(kind=n),k,'필터')),
                ('주파수',f'{hz:g} Hz',lambda:self.number('주파수 Hz',hz,1,rate/2-1,lambda v:self.eq_change(hz=v))),
                ('게인',f'{gain:+g} dB' if k<3 else '—',lambda:self.number('게인 dB',gain,-12,12,lambda v:self.eq_change(db=v)) if k<3 else self.notify('이 필터는 게인을 사용하지 않습니다')),
                ('Q',f'{q:g}',lambda:self.number('Q',q,.05,100,lambda v:self.eq_change(q=v))),
                ('적용 채널','전체' if ch<0 else str(ch+1),lambda:self.picker_menu(['전체']+list(range(1,channels+1)),lambda n:(self.eq_change(ch=n-1),self.focus_band(i)),ch+1,'적용 채널'))]
        for j,item in enumerate(fields):self.field(x+j*((w+8)//6),y,(w+8)//6-8,*item)
        y+=75
        self.field(x,y,145,'프리앰프',f'{sliders[0].get():+g} dB',lambda:self.number('프리앰프 dB',sliders[0].get(),-12,0,lambda v:(setattr(self,'undo_state',self.eq_state()),self.preamp(v))))
        self.pill(x+163,y+11,110,'밴드 초기화',lambda:self.eq_change(db=0,kind=0,q=1,ch=-1))
        self.pill(x+281,y+11,94,'되돌리기',self.undo_eq)
        self.pill(x+w-232,y+11,110,'EQ 열기',loadeq)
        self.pill(x+w-110,y+11,110,'EQ 저장',saveeq,True)
        if y+87<h:self.txt(x,y+83,'점을 끌어 주파수와 게인을 조절하세요. 휠로 Q를 바꾸고 각 항목을 눌러 값을 입력할 수 있습니다.',13,GREY,False,w)
    def preamp(self,v):
        sliders[0].set(v);dll.set(0,sliders[0].get())
    def sound(self,x,y,w,h):
        self.txt(x,y+18,'사운드 스튜디오',25,WHT,True)
        self.txt(x+224,y+20,'Direct · DSP 미적용' if actual_bits else f'{rate/1000:g} kHz  ·  {channels} ch',13,GREY,True,w-620 if w>=810 else w-500)
        if self.module=='파라메트릭 EQ':
            self.pill(x+w-270,y,113,'A / B   ·   '+self.eq_slot,self.compare_eq)
            if w>=810:self.pill(x+w-390,y,108,'전체 초기화',self.clear_eq)
        self.pill(x+w-144,y,144,'보정 우회 중' if bypass else '보정 켜짐',ab,not bypass)
        tabs=['파라메트릭 EQ','컨볼루션','채널 설정','신호 경로','원격 제어']
        for i,tab in enumerate(tabs):
            a=x+i*(w//5);sel=tab==self.module
            self.txt(a+(w//5)//2,y+69,tab,15,CORAL if sel else GREY,True,center=True)
            self.rect(a,y+90,w//5,2,CORAL if sel else '#32323d',1)
            self.action(a,y+47,w//5,45,lambda name=tab:self.switch_view(name))
        y+=107
        if self.module==tabs[0]:self.draw_eq(x,y,w,h)
        elif self.module==tabs[1]:
            self.rect(x,y,w,163,'#21212a',15)
            self.pic(asset('1.png'),x+19,y+20,124,123,10)
            self.txt(x+166,y+40,'필터 비활성' if not loadedIR or not wet or bypass or actual_bits else '필터 적용 중',13,CORAL,True)
            self.txt(x+166,y+75,Path(loadedIR).name if loadedIR else '임펄스 응답 불러오기',22,WHT,True,w-188)
            self.txt(x+166,y+114,ir['text'] if loadedIR else 'WAV · ZIP · CFG',14,GREY,False,w-185)
            self.pill(x,y+188,145,'필터 변경' if loadedIR else '필터 선택',loadir,True,0xe710)
            if loadedIR:
                self.pill(x+160,y+188,140,'IR 끄기' if wet else 'IR 켜기',irbtn.invoke)
                self.pill(x+w-125,y+188,125,'필터 제거',removeIR)
            self.txt(x,y+269,'현재 출력에 맞는 필터를 자동으로 선택합니다. 필터 이득은 정규화하지 않습니다.',14,GREY,False,w)
        elif self.module==tabs[2]:
            self.route_panel(x,y,w,h)
        elif self.module==tabs[3]:
            for j,(name,v) in enumerate(self.signal_chain()):
                yy=y+j*45
                if j<5:self.d.line((x+17,yy+21,x+17,yy+66),fill='#484856',width=2)
                self.d.ellipse((x+11,yy+15,x+23,yy+27),fill=self.signal_color())
                self.txt(x+44,yy+21,name,14,GREY,True);self.txt(x+190,yy+21,v,15,WHT,True,w-195,raw=True)
            self.pill(x,y+275,149,'출력 설정',lambda:self.nav('설정'))
        else:
            self.txt(x,y+34,'Tailscale 리모컨',22,WHT,True)
            self.txt(x,y+86,'같은 Tailscale 네트워크에서 휴대폰 브라우저로 연결하세요.',15,GREY)
            self.rect(x,y+120,w,75,'#24242d',14)
            self.txt(x+20,y+156,net['text'] if remote else '원격 제어 꺼짐',18,WHT,True,w-40)
            self.pill(x,y+219,152,'연결 정보 복사' if remote else '원격 켜기',lambda:self.copy_path(net['text']) if remote else network(),True)
    def route_panel(self,x,y,w,h):
        i=min(self.route_id,channels-1)
        if self.routing is None:self.routing=[[j,0,0,0] for j in range(channels)]
        route=self.routing[i]
        def update(j,v):
            route[j]=v;dll.mapping(i,*route)
        def feed(v):
            cross.set(v);dll.set(11,v/100)
        self.txt(x,y+15,'스피커 설정',19,WHT,True)
        self.txt(x,y+48,'채널별 변경은 현재 출력 세션에 바로 적용됩니다.',14,GREY)
        for k,(name,value,fn) in enumerate([
            ('출력 채널',f'OUT {i+1}',lambda:self.picker_menu(range(1,channels+1),lambda n:setattr(self,'route_id',n))),
            ('입력 채널',f'IN {route[0]+1}',lambda:self.picker_menu(range(1,channels+1),lambda n:update(0,n))),
            ('게인',f'{route[1]:+g} dB',lambda:self.number('게인 dB',route[1],-30,6,lambda v:update(1,v))),
            ('지연',f'{route[2]:g} ms',lambda:self.number('지연 ms',route[2],0,100,lambda v:update(2,v))),
            ('위상','반전' if route[3] else '정상',lambda:update(3,1-route[3]))]):
            self.field(x+k*(w//5),y+77,w//5-8,name,value,fn)
        self.txt(x,y+193,'헤드폰 크로스피드',19,WHT,True)
        self.txt(x,y+225,'스테레오 출력 전용  ·  700 Hz',14,GREY)
        self.field(x,y+252,198,'혼합 강도',f'{cross.get():g}%',lambda:self.number('강도 %',cross.get(),0,100,feed))

    @staticmethod
    @lru_cache(64)
    def source_depth(p):
        if p.suffix.lower()=='.wav':
            depth=bits(p)
            if depth:return f'   ·   {depth} bit'
        return ''
    def signal_color(self):
        if not active or not 0<=index<len(songs):return GREY
        return '#bea0ff' if actual_bits else '#74cafa' if bypass else '#69dabb'
    def signal_chain(self):
        p=songs[index] if 0<=index<len(songs) else None
        fmt={1:'U8',2:'S16',3:'S24',4:'S32',5:'F32'}.get(int(dll.get(8)),'—')
        original=tr('곡을 선택하세요')
        if p:
            original=(p.suffix[1:].upper()+'   ·   '+sourceformat+self.source_depth(p)) if p.suffix.lower()!='.dsf' else sourceformat
        processing=f'{rate/1000:g} kHz   ·   {channels} ch'
        if actual_bits:processing+=f'   ·   Direct {actual_bits} bit'
        elif p and sourceformat.split(' ')[0]!=str(rate):processing+='   ·   '+tr('샘플레이트 변환')
        effects=['EQ',tr('프리앰프')+f' {sliders[0].get():+g} dB']
        if wet and loadedIR:effects.append('FIR')
        if cross.get() and channels==2:effects.append('Crossfeed')
        dsp=tr('우회') if bypass or actual_bits else '  ·  '.join(effects)
        vol=tr('볼륨 우회') if actual_bits else f'{volumeSlider.get():g}%'
        mode=tr('독점' if actual_ex else '공유')
        stream=f'{mode}   ·   {dll.get(6)/1000:g} kHz   ·   {int(dll.get(7))} ch   ·   {fmt}'
        endpoint=tr('Windows 기본 출력') if current_id=='default' else source
        return [('음원',original),('처리 형식',processing),('DSP',dsp),('앱 볼륨',vol),
                ('WASAPI',stream if active else tr('연결 안 됨')),('출력',endpoint if active else tr('장치 선택'))]
    def signal(self):
        self.dismiss_outputs();self.hide_hint()
        panel=tk.Canvas(shell,bg=INK,bd=0,highlightthickness=0,takefocus=True)
        self.output_popup=panel
        panel.signal_state=None
        panel.bind('<Escape>',self.dismiss_outputs)
        panel.bind('<FocusOut>',self.dismiss_outputs)
        def choose_action(x,y):
            if y<52 and x>350:self.dismiss_outputs()
            elif y>=391:
                self.dismiss_outputs()
                if x<204:self.module='신호 경로';self.nav('사운드')
                else:self.output_list()
        panel.bind('<Button-1>',lambda e:choose_action(e.x,e.y))
        panel.bind('<Return>',lambda e:choose_action(100,410))
        panel.bind('<Motion>',lambda e:panel.config(cursor='hand2' if e.y>=391 or (e.y<52 and e.x>350) else ''))
        self.paint_signal(panel);panel.focus_set()
    def paint_signal(self,panel):
        chain=self.signal_chain()
        color=self.signal_color()
        state=(chain,color,self.w,self.bar,i18n.lang)
        if state==panel.signal_state:return
        panel.signal_state=state
        width,height=408,446
        x,y=self.w-702,self.bar-height-8
        panel.place(x=x,y=y,width=width,height=height)
        saved=self.im,self.d
        self.menu_surface(x,y,width,height)
        self.txt(21,26,'신호 경로',18,WHT,True)
        self.ico(width-25,26,0xe8bb,13,GREY)
        self.d.line((16,52,width-16,52),fill='#41414b')
        for i,(label,value) in enumerate(chain):
            cy=82+i*56
            if i<5:self.d.line((35,cy,35,cy+56),fill='#525361',width=2)
            self.rect(18,cy-17,35,35,'#373743',12)
            self.ico(35,cy,(0xe8d6,0xe9d9,0xe9e9,0xe767,0xe839,0xe7f4)[i],16,color)
            self.txt(66,cy-10,label,12,GREY,True)
            self.txt(66,cy+10,value,14,WHT,True,width-84,raw=True)
        self.d.line((16,391,width-16,391),fill='#41414b')
        self.d.line((204,408,204,431),fill='#474752')
        self.txt(102,418,'상세 경로',14,WHT,True,center=True)
        self.txt(306,418,'출력 장치 선택',14,CORAL,True,center=True)
        panel.photo=ImageTk.PhotoImage(self.im)
        panel.delete('all');panel.create_image(0,0,anchor='nw',image=panel.photo)
        self.im,self.d=saved
    def more_audio(self,x,y,w,h):
        self.txt(x,y+22,'고급 오디오',26,WHT,True)
        self.pill(x+w-144,y,144,'출력 설정',lambda:self.nav('설정'))
        self.txt(x,y+70,'재생 전환',16,WHT,True)
        def set_combo(box,n):
            box.current(n)
            if box==fade:queue()
        def pick(box):
            self.picker_menu(box['values'],lambda n:set_combo(box,n),box.current())
        cw=(w-14)//2
        self.field(x,y+94,cw,'크로스페이드 · 초',fade.get()+' s',lambda:pick(fade))
        self.field(x+cw+14,y+94,cw,'장치 초기화 지연 · 적용 후 반영',delay.get()+' ms',lambda:pick(delay))
        self.txt(x,y+193,'볼륨 및 출력 방식',16,WHT,True)
        self.field(x,y+218,cw,'소프트웨어 볼륨','고정 100%' if volumeSlider['state']=='disabled' else '가변',lambda:volumeSlider.config(state='normal') if volumeSlider['state']=='disabled' else fixed())
        def set_direct():
            direct.set(not direct.get());switch()
        self.field(x+cw+14,y+218,cw,'Direct · PCM WAV / DSF DoP','켜짐' if direct.get() else '꺼짐',set_direct)
        self.txt(x,y+309,'Direct는 DSP와 앱 볼륨을 우회합니다. 전환하기 전에 앰프 볼륨을 낮춰 주세요.',13,GREY,False,w)
        self.pill(x,y+350,132,'DAC 볼륨',hardware)
        self.pill(x+148,y+350,132,'출력 적용',apply,True)
        self.pill(x+w-140,y+350,140,'기존 설정 창',self.config)

    def footer(self):
        w=self.w;self.begin(w,96,'#202027');self.off=self.bar;self.foot=[];self.areas=self.foot
        self.d.line((0,0,w,0),fill='#373741')
        p=songs[index] if 0<=index<len(songs) else None
        self.d.ellipse((76,24,124,72),fill=WHT)
        if dll.get(1):
            for dx in (-7,2):self.rect(100+dx,40,5,16,INK,1)
        else:self.d.polygon([(95,38),(95,58),(109,48)],fill=INK)
        self.action(75,22,50,52,self.toggle)
        for xx,ic,fn in [(38,0xe892,lambda:self.step(-1)),(162,0xe893,lambda:self.step(1)),(w-426,0xe8b1,shuffle),(w-382,0xe8ee,self.loop),(w-338,0xe142,lambda:self.nav('대기열'))]:
            self.ico(xx,48 if xx<=162 else 34,ic,20 if xx<=162 else 17,CORAL if (fn==self.loop and repeat.current()) or (xx==w-338 and self.page=='대기열') else WHT)
            self.action(xx-20,26 if xx<=162 else 12,40,44,fn)
        if repeat.current()==1:self.txt(w-369,21,'1',10,CORAL)
        self.d.line((195,18,195,78),fill='#3b3b43')
        self.pic(thumb(p,66) if p else asset('sleeve.png'),218,15,66,66,6)
        self.action(218,12,66,70,lambda:self.nav('홈'))
        badge=102 if w>=1080 else 35
        left=w-494-badge
        self.rect(left,17,badge,34,'#34343f',17)
        dot=left+17
        self.d.ellipse((dot-5,29,dot+5,39),fill=self.signal_color())
        if badge>35:self.txt(left+30,33,'신호 경로',13,WHT,True,70)
        self.action(left,10,badge,45,self.signal)
        self.txt(301,21,(tags(p)[0] or p.stem) if p else '재생 중인 곡 없음',16,WHT,True,w-800-badge,raw=bool(p))
        self.txt(301,45,(tags(p)[1] or p.parent.name) if p else 'LUMA',13,GREY,False,w-800-badge,raw=bool(p))
        self.action(300,8,w-800-badge,47,self.signal)
        if p:
            self.ico(w-470,34,0xeb52 if p in favorites else 0xeb51,17,CORAL if p in favorites else GREY)
            self.action(w-490,12,40,44,star)
        sw=w-722;sx=349
        self.seekbox=(sx,sw);self.action(sx,58,sw,27,'seek')
        v=getattr(self,'preview',0) if self.dragging=='seek' and duration>0 else max(0,min(1,dll.get(0)/duration)) if duration>0 else 0
        self.txt(301,71,stamp(v*max(0,duration)),12,GREY)
        self.txt(sx+sw+11,71,stamp(max(0,duration)),12,GREY)
        self.rect(sx,70,sw,4,'#52525f',2)
        if v:self.rect(sx,70,max(2,int(sw*v)),4,CORAL,2)
        self.d.line((w-300,18,w-300,78),fill='#3b3b43')
        self.ico(w-266,32,0xe9e9,18,CORAL if not bypass and not actual_bits else GREY)
        self.action(w-287,10,41,43,lambda:self.nav('사운드'))
        self.txt(w-267,67,'가',15,WHT,True,center=True);self.action(w-286,54,38,32,lyricWindow)
        self.ico(w-218,30,0xe7f4,19)
        self.txt(w-197,29,source if active else '출력 설정',14,WHT,True,162)
        self.ico(w-22,30,0xe70d,12,GREY)
        self.action(w-236,10,230,38,self.output_list)
        self.action(w-236,49,36,37,self.mute);self.ico(w-218,66,0xe767 if volumeSlider.get() else 0xe74f,17)
        self.volbox=(w-193,125);self.action(w-193,52,125,30,'vol')
        fixedout=actual_bits or volumeSlider['state']=='disabled'
        self.rect(w-193,64,125,4,'#505059',2);vw=125 if fixedout else int(125*volumeSlider.get()/100)
        if vw:self.rect(w-193,64,vw,4,GREY if fixedout else WHT,2)
        self.d.ellipse((w-198+vw,61,w-188+vw,71),fill=WHT)
        self.txt(w-34,65,'고정' if fixedout else f'{volumeSlider.get():.0f}%',12,GREY,center=True)
        self.footpic=ImageTk.PhotoImage(self.im);self.c.delete('foot');self.c.create_image(0,self.bar,image=self.footpic,anchor='nw',tags='foot');self.c.tag_raise('tip')

    def loop(self):
        repeat.current((repeat.current()+1)%3);queue();self.notify(repeat.get())
    def snapshot(self,path):
        self.render()
        a=Image.new('RGB',(self.w,self.h))
        a.paste(ImageTk.getimage(self.mainpic),(0,0));a.paste(self.im,(0,self.bar))
        ImageDraw.Draw(a).text((self.x+40,42),tr('곡, 앨범, 아티스트 검색'),font=font(14,False,True,False),fill=GREY,anchor='lm')
        a.save(path)


select_language(prefs.get('language','ko'))
desk=Desk()
desk.preamp(prefs.get('pre',0));cross.set(prefs.get('feed',0));dll.set(11,cross.get()/100)
if test:
    desk.w=1260;desk.h=810
    desk.c.winfo_width=lambda:1260
    desk.c.winfo_height=lambda:810
    connect();desk.snapshot(data/'preview.png')
    for i in range(4):mode.current(i);layout();app.update()
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/'sample.wav'
        with wave.open(str(p),'wb') as f:
            f.setparams((2,2,48000,0,'NONE',''));f.writeframes(bytes(48000*4))
        songs[:]=[p];remember();persist('test');select_list('test')
        choose(0,False);assert active and duration==1
        star();assert p in favorites
        assert desc(p);mini();lyricWindow();focus();app.update()
        dll.stopDevice();dll.prepare(48000,2)
    for page in ['아티스트','설정','앨범','홈','사운드','최근 재생','재생목록','모든 곡','즐겨찾기']:
        desk.page=page;desk.render()
    tick();close()
    (data/'selftest.log').write_text('PASS GUI, library, WASAPI, DSP views',encoding='utf-8')

else:
    connect();tick()
    if not songs and desk.database:desk.nav('홈')
    shell.update_idletasks();trim_frame();shell.deiconify()
    if shell.winfo_screenheight()<880 or shell.winfo_screenwidth()<1280:shell.state('zoomed')
    shell.mainloop()
