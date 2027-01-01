from audio_api import *
import wave,array
def wav(name,rate,c,x):
    f=str(path/name)
    with wave.open(f,'wb') as w:
        w.setparams((c,2,rate,0,'NONE',''))
        w.writeframes(array.array('h',x).tobytes())
    return f
def render(n,c=2):
    a=(ct.c_float*(c*n))()
    dll.set(7,1);dll.testRender(a,n)
    return list(a)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    path=Path(folder)
    dll.set(6,1)
    for r in [44100,48000,96000,192000]:
        dll.prepare(r,2)
        a=wav('a.wav',r,2,[8192,-8192]*791)
        b=wav('b.wav',r,2,[16384,8192]*903)
        assert probe(a)==(r,2)
        assert dll.prepare(r,2) and dll.track(a)>0 and dll.preload(b,1,0)
        y=render(1800)
        assert y==[.25,-.25]*791+[.5,.25]*903+[0.]*212
        assert dll.get(2)
        print('gapless PCM',r)
    dll.track(a);dll.preload(b,2,1)
    y=render(1600)
    assert .25<y[700*2]<.5 and y[790*2]==.5
    print('crossfade OK')
    dll.prepare(48000,6)
    f=wav('ch.wav',48000,6,[4096,8192,0,0,0,0]*512)
    assert dll.track(f)>0 and dll.mapping(5,1,0,0,0)
    assert render(1,6)==[.125,.25,0,0,0,.25]
    dll.track(f);assert dll.mapping(5,1,0,1,1)
    y=render(50,6)
    assert y[5]==0 and y[48*6+5]==-.25
    print('mapping OK')
    dll.prepare(48000,2)
    ir=wav('ir.wav',48000,1,[16384]+[0]*776+[8192])
    i=wav('imp.wav',48000,2,[16384,0]+[0]*2046)
    cfg=path/'filter.cfg'
    cfg.write_text('48000 2 2 0\n0 0\n0 0\nir.wav\n0\n0.0\n1.0')
    with zipfile.ZipFile(path/'test.zip','w') as z:
        z.write(cfg,'filter.cfg');z.write(ir,'ir.wav')
    print(package(path/'test.zip',48000,2))
    assert dll.track(i)>0
    y=render(2048)
    assert abs(y[1]-.25)<1e-6 and abs(y[1555]-.125)<1e-6 and y[0]==0
    with zipfile.ZipFile(path/'multi.zip','w') as z:
        z.write(ir,'48.wav');z.write(a,'192.wav')
    assert '48.wav' in package(path/'multi.zip',48000,2)
    with zipfile.ZipFile(path/'bad.zip','w') as z:z.writestr('../test.wav',b'bad')
    try:package(path/'bad.zip',48000,2)
    except ValueError:pass
    else:raise AssertionError()
    long=wav('long.wav',48000,1,[16384]+[0]*288000)
    print(package(long,48000,2))
    dll.beginIR();dll.commitIR()
    assert dll.bandConfig(31,1000,6,1,0,0)
    sine=wav('sine.wav',48000,2,[int(8192*math.sin(2*math.pi*i/48)) for i in range(4800) for j in range(2)])
    dll.track(sine);y=render(4800)
    assert .49<max(y[-960::2])<.51 and max(y[1::2])==.25
    print('EQ OK')
    for bit in (16,24):
        p=str(path/f'{bit}.wav')
        raw=bytes(range(256))*6
        with wave.open(p,'wb') as f:
            f.setparams((2,bit//8,44100,0,'NONE',''));f.writeframes(raw)
        dll.prepare(44100,2);dll.directMode(bit)
        assert dll.track(p)>0
        b=ct.create_string_buffer(len(raw))
        dll.set(7,1);dll.directRender(b,len(raw)//(bit//4))
        assert b.raw==raw
        print('direct bytes pass',bit)
    import struct
    dsf=path/'dop.dsf'
    header=struct.pack('<4sQQQ4sQ6IQII4sQ',b'DSD ',28,8284,0,b'fmt ',52,1,0,2,2,2822400,1,32768,4096,0,b'data',8204)
    dsf.write_bytes(header+bytes([1,2,4,8])*1024+bytes([16,32,64,128])*1024)
    assert probe(dsf)==(176400,2)
    dll.prepare(176400,2);dll.directMode(24);assert dll.track(str(dsf))>0
    out=ct.create_string_buffer(12)
    dll.set(7,1);dll.directRender(out,2)
    assert list(out.raw)==[64,128,5,4,8,5,16,32,250,1,2,250],list(out.raw)
    print('DSF DoP framing OK')
    dll.directMode(0)
    dll.prepare(48000,2)
    assert dll.scan()>0
    assert dll.output(-1,0)
    print('shared',dll.get(6),dll.get(7))
    dll.stopDevice();dll.prepare(48000,2);dll.shutdownAudio()

