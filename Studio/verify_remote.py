import studio_server as s
import qr
import hashlib,http.client,tempfile,threading,json,time
from pathlib import Path
from ipaddress import ip_address
h=s.server('127.0.0.1',True,0)
threading.Thread(target=h.serve_forever,daemon=True).start()
def send(key,cmd,**more):
    c=http.client.HTTPConnection(*h.server_address)
    c.request('POST','/sync',json.dumps(dict(cmd=cmd,**more)),{'X-Luma':key})
    r=c.getresponse();return r.status,json.loads(r.read())
def get(key,path,**headers):
    c=http.client.HTTPConnection(*h.server_address)
    c.request('GET',path,headers={'X-Luma':key,**headers})
    r=c.getresponse();return r.status,r.read()
s.state={'queue':['Track 1','Track 2']};s.last=time.monotonic()
assert send('bad',1)[0]==403
for cmd in (1,0,'shuffle','back','forward','star','pause','repeat','mute'):
    assert send(s.pin,cmd)==(200,s.state)
    assert s.pending.popleft()[1]==cmd
track='0123456789ab'
for cmd,value in (('seek',.5),('volume',40.0),('up',3),('drop',0),('play_track',track),('play_album',track),('queue_next',track),('queue_add',track),('like',track),('unlike',track)):
    assert send(s.pin,cmd,value=value)[0]==200
    assert s.pending.popleft()[1]==(cmd,value)
for cmd,value in ((9999,None),(-1,None),(True,None),('seek',1.1),('seek',float('nan')),('seek','0'),('seek',None),('volume',101),('volume',True),('up',1.5),('drop',-1),
                  ('play_track','..\\secret.wav'),('play_track',5),('close',None),(['seek'],1),({},1),('like','short'),
                  ('take',None),('take',{}),('take',dict(ids=[],index=0,pos=0)),('take',dict(ids=[track],index=1,pos=0)),('take',dict(ids=[track,'../x'],index=0,pos=0)),
                  ('take',dict(ids=[track],index=True,pos=0)),('take',dict(ids=[track],index=0,pos=float('nan'))),('take',dict(ids=[track]*1501,index=0,pos=0))):
    assert send(s.pin,cmd,value=value)[0]==200 and not s.pending,(cmd,value)

assert send(s.pin,'take',value=dict(ids=[track]*1500,index=3,pos=12.5))[0]==200
assert s.pending.popleft()[1]==('take',((track,)*1500,3,12.5))

# The queue travels once per revision, and a row number from an older queue is ignored.
s.state={'rev':4,'queue':['Track 1'],'index':0};s.last=time.monotonic()
assert send(s.pin,None,rev=3)[1]==s.state and send(s.pin,None,rev=4)[1]=={'rev':4,'index':0}
send(s.pin,0,rev=3);send(s.pin,'drop',value=0,rev=3);assert not s.pending
send(s.pin,0,rev=4);assert s.pending.popleft()[1]==0

# Covers and the library need the code, and are answered by the player thread.
asked=[];stop=False;songs={}
def player():
    while not stop:
        for want in s.take(4):
            if want[0]=='file':s.answer(want,songs.get(want[1],''));continue
            asked.append(want);s.answer(want,'[["a"]]' if want[0]=='library' else b'\xff\xd8' if want[1]==track else b'')
        time.sleep(.01)
threading.Thread(target=player,daemon=True).start()
for path in ('/library',f'/art/{track}/144'):
    assert get('bad',path)[0]==404 and get(s.pin,path,Host='example.com')[0]!=200
assert not asked
assert get(s.pin,f'/art/{track}/144')==(200,b'\xff\xd8')==get(s.pin,f'/art/{track}/144') and len(asked)==1
assert get(s.pin,'/art/aaaaaaaaaaaa/144')[0]==404
for path in (f'/art/{track}/5000','/art/../../Remote.html','/art/short/144','/Credits.txt'):
    assert get(s.pin,path)[0]==404
assert len(asked)==2
both=[];ts=[threading.Thread(target=lambda:both.append(get(s.pin,'/library'))) for _ in range(2)]
for t in ts:t.start()
for t in ts:t.join()
assert both==[(200,b'[["a"]]')]*2 and len(asked)==4

# Music for listening on the phone: only with the cookie that a signed request receives, whole or in ranges.
folder=tempfile.TemporaryDirectory();music=bytes(range(256))*1000;song=Path(folder.name)/'노래 1.flac';song.write_bytes(music)
songs.update({track:str(song),'b'*12:str(song.with_name('gone.mp3'))})
c=http.client.HTTPConnection(*h.server_address);c.request('POST','/sync','{}',{'X-Luma':s.pin});r=c.getresponse();r.read()
cookie=r.getheader('Set-Cookie');assert 'HttpOnly' in cookie and 'SameSite=Strict' in cookie and 'Path=/stream' in cookie and s.pin not in cookie
c=http.client.HTTPConnection(*h.server_address);c.request('POST','/sync','{}',{'X-Luma':'bad'});r=c.getresponse();r.read();assert r.status==403 and not r.getheader('Set-Cookie')
def listen(path,wanted=None,cookie=cookie.split(';')[0]):
    c=http.client.HTTPConnection(*h.server_address);c.request('GET',path,headers={**({'Cookie':cookie} if cookie else {}),**({'Range':wanted} if wanted else {})})
    r=c.getresponse();return r.status,r.read(),r.getheader('Content-Range'),r.getheader('Content-Type')
url='/stream/'+track;size=len(music)
assert listen(url)==(200,music,None,'audio/flac')
assert listen(url,'bytes=0-1')==(206,music[:2],f'bytes 0-1/{size}','audio/flac')
assert listen(url,'bytes=255990-')[:3]==(206,music[255990:],f'bytes 255990-{size-1}/{size}')
assert listen(url,'bytes=-10')[1]==music[-10:] and listen(url,'bytes=5-99999999')[1]==music[5:]
assert listen(url,f'bytes={size}-')[:3]==(416,b'',f'bytes */{size}') and listen(url,'bytes=9-2')[0]==416
assert listen(url,'bytes=x')[0]==200
for path,key in ((url,None),(url,'luma=bad'),(url,'luma='+s.pin),('/stream/'+'b'*12,cookie),('/stream/'+'c'*12,cookie),('/stream/../Remote.html',cookie),('/stream/',cookie)):
    assert listen(path,None,key and key.split(';')[0])[0]==404,path
folder.cleanup()
stop=True
page=get('','/')[1].decode('utf-8');assert page.startswith('<!doctype html>') and s.pin not in page

# This matrix was decoded with an independent QR reader when it was written.
m=qr.matrix('http://100.127.255.255:8765/#abcdefghjkmn')
assert hashlib.sha256(''.join('01'[v] for r in m for v in r).encode()).hexdigest().startswith('891418211f8819d5')

# Only nearby addresses may connect, the port is not shared, and it can be used again right after turning off.
assert all(h.verify_request(None,(ip,1)) for ip in ('192.168.0.9','10.1.2.3','172.20.1.1','100.101.102.103'))
assert not any(h.verify_request(None,(ip,1)) for ip in ('8.8.8.8','203.0.114.7','1.1.1.1'))
address=s.home_address();assert address is None or ip_address(address).is_private
port=h.server_address[1]
try:s.server('127.0.0.1',True,port).server_close();raise SystemExit('port was shared')
except OSError:pass
h.shutdown();h.server_close()
h=s.server('127.0.0.1',True,port);threading.Thread(target=h.serve_forever,daemon=True).start()
assert send('bad',1)[0]==403
h.shutdown();h.server_close()
print('Remote relay, covers, library, music, QR and authentication OK')
