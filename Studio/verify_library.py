"""Tags, names in every script, and going on after an error: files that are held, a lost output, tracks that cannot be opened."""
import tempfile,os,sys
from pathlib import Path
temp_root=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['LOCALAPPDATA']=temp_root.name
sys.argv.append('--test')
src=Path('LumaApp.py').read_text(encoding='utf-8')
exec(src[:src.index('desk=Desk()')])
sys.excepthook=sys.__excepthook__
desk=Desk();desk.c.winfo_width=lambda:1260;desk.c.winfo_height=lambda:810
music=Path(temp_root.name)/'Music';music.mkdir()
def pump(until,seconds=8):
    end=time.time()+seconds
    while not until() and time.time()<end:shell.update();time.sleep(.005)
    assert until()
def silent_wav(name,seconds=4):
    f=music/name
    with wave.open(str(f),'wb') as w:w.setparams((2,2,48000,0,'NONE',''));w.writeframes(bytes(int(48000*4*seconds)))
    return f
def mp3(name,title,artist,album):
    def part(key,value):
        raw=b'\x01'+value.encode('utf-16');return key+len(raw).to_bytes(4,'big')+b'\0\0'+raw
    head=part(b'TIT2',title)+part(b'TPE1',artist)+part(b'TALB',album);n=len(head);f=music/name
    f.write_bytes(b'ID3\x03\0\0'+bytes(((n>>21)&127,(n>>14)&127,(n>>7)&127,n&127))+head+(b'\xff\xfb\x90\x00'+bytes(413))*100);return f
# Tags are read in the background, kept in the database, and read again when the file changes.
one,two=mp3('1.mp3','桜の恋','気楽な歌','첫 앨범'),mp3('2.mp3','Dvořák','فيروز','첫 앨범')
db.executemany('INSERT INTO tracks(path) VALUES(?)',[(str(one),),(str(two),)]);db.commit()
assert tags(one)==['']*5
threading.Thread(target=read_tags,daemon=True).start();tick();desk.nav('앨범')
pump(lambda:tags(one)[:3]==['桜の恋','気楽な歌','첫 앨범'] and tags(two)[1]=='فيروز')
desk.render();groups,artists=desk.grouped();assert [(n,len(ps)) for (n,_),ps in groups.items()]==[('첫 앨범',2)] and set(artists)=={'気楽な歌','فيروز'}
assert db.execute('SELECT count(*) FROM details').fetchone()==(2,) and examine(one) is None
desk.query='気楽';assert desk.results()==[one];desk.query=''
mp3('1.mp3','새 제목','새 가수','첫 앨범');os.utime(one,ns=(1,time.time_ns()+10**9));unread[one]=None;unread_more.set()
pump(lambda:tags(one)[0]=='새 제목');desk.query='새 제목';assert desk.results()==[one];desk.query=''
gone=music/'gone.mp3';tags(gone);pump(lambda:str(gone) in known);assert tags(gone)==['']*5 and not db.execute('SELECT 1 FROM details WHERE path=?',(str(gone),)).fetchone()
# Every script is drawn. Only names need it, the texts of LUMA stay with the usual font.
desk.begin(600,60,INK);blank=desk.im.tobytes()
for name in ('桜の恋','爱情这首歌','รักเธอ','نسم علينا','Sơn Tùng','🎵'):
    assert not all(drawable(c,True) for c in name);pic,w=words(name,15,True,0,WHT);assert pic.getbbox() and 10<w<200
    desk.begin(600,60,INK);assert desk.txt(20,30,name,15,WHT,True,raw=True)==20+w and desk.im.tobytes()!=blank
assert words('桜の恋 '*30,15,True,120,WHT)[1]<=120
for ko,en in i18n.EN.items():assert all(drawable(c,b) for c in ko+en for b in (False,True)),ko
desk.begin(600,60,INK);desk.txt(20,30,'한글',raw=True);a=desk.im.tobytes();desk.begin(600,60,INK);desk.txt(20,30,unicodedata.normalize('NFD','한글'),raw=True);assert desk.im.tobytes()==a
# Names of the listener are never translated.
i18n.lang='en'
for name in ('홈','남은 이야기','남은 '):desk.popup([('지금 재생',lambda:None)],0,0,name=name);assert desk.menu_title==name and desk.menu_items[0][0]=='Play now' and tr(name)
i18n.lang='ko';desk.dismiss_outputs()
# Something that is held for a moment stops neither the player nor its screen.
a,b,c=silent_wav('a.wav',1),silent_wav('b.wav'),silent_wav('c.wav')
songs[:]=[a,b,c];remember();connect();choose(0);test=False
held=open(settings,'w');save_settings();held.close();save_settings();assert json.loads(settings.read_text(encoding='utf-8'))['at'][1]==str(a)
real_picture,thumb=thumb,lambda *args:1/0
pump(lambda:(data/'error.log').is_file());thumb=real_picture;(data/'error.log').unlink()
pump(lambda:index==1 and dll.get(1));test=True
# A lost output is opened again, and playing goes on. While it is away nothing is played elsewhere.
get,output=dll.get,dll.output;at=dll.get(0);opened=[]
def reopened(*args):
    dll.get=get;opened.append(args);return output(*args)
dll.get=lambda i:1 if i==9 else get(i);dll.output=reopened
pump(lambda:opened);assert active and not lost and dll.get(1) and index==1 and dll.get(0)>=at
dll.get=lambda i:1 if i==9 else get(i);dll.output=lambda *args:0
pump(lambda:not active);assert lost=='default' and not dll.get(1) and desk.notice==LOST
play();assert not dll.get(1);desk.play_at(2);assert index==1 and not active
dll.get=get;dll.output=output;pump(lambda:active);assert not lost and index==1 and not dll.get(1)
play();assert dll.get(1)
# A track that cannot be opened leaves the one that plays alone.
bad=music/'bad.mp3';bad.write_bytes(b'not music'*50);waiting=songs[:]
desk.play_one(bad);assert index==1 and dll.get(1) and songs==waiting and desk.notice
track=dll.track;dll.track=lambda p:-1.;desk.play_at(2);dll.track=track;assert index==1 and dll.get(1)
# A favorite is kept for a track outside the library as well.
db.execute('DELETE FROM tracks WHERE path=?',(str(b),));db.commit();star()
assert db.execute('SELECT fav FROM tracks WHERE path=?',(str(b),)).fetchone()==(1,);star();assert b not in favorites
# The phone gets the part of a long queue around the current track, and its row numbers count from there.
many=[music/f'{i}.wav' for i in range(4000)];many[2000]=b;songs[:]=many;index=2000;dll.set(7,0)
known.update((str(p),(1,['']*5)) for p in many)
now=remote_state(False);assert len(now['queue'])==1500 and now['queue'][now['index']][0]==track_id(b)
rev=now['rev'];index=2500;assert remote_state(False)['rev']==rev;index=2000
remote_cmd(('drop',remote_state(False)['index']+1));assert len(songs)==3999 and songs[2001]==many[2002] and index==2000
ids=tuple(x[0] for x in remote_state(False)['queue']);remote_cmd(('take',(ids,now['index'],1.)));assert len(songs)==3999 and index==2000 and songs[index]==b and dll.get(1)
# ZIP filters open when Windows gives the temporary folder in its short form.
short=ct.create_unicode_buffer(400);folder=music/'a long folder name';folder.mkdir();ct.windll.kernel32.GetShortPathNameW(str(folder),short,400)
with zipfile.ZipFile(music/'f.zip','w') as z:z.write(silent_wav('ir.wav',.01),'ir.wav')
tempfile.tempdir=short.value;assert 'routes' in package(music/'f.zip',48000,2);tempfile.tempdir=None
dll.stopDevice();dll.prepare(48000,2);close()
print('Library: tags, scripts, held files, lost output and broken tracks OK')
