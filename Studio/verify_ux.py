import tempfile,os,sys
from pathlib import Path
temp_root=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['LOCALAPPDATA']=temp_root.name
sys.argv.append('--test')
src=Path('LumaApp.py').read_text(encoding='utf-8')
exec(src[:src.index('desk=Desk()')])
sys.excepthook=sys.__excepthook__
desk=Desk()
desk.c.winfo_width=lambda:1260
desk.c.winfo_height=lambda:810
def example(name):
    f=Path(temp_root.name)/'Luma Test'/f'{name}.wav'
    f.parent.mkdir(exist_ok=True)
    with wave.open(str(f),'wb') as w:
        w.setparams((2,2,48000,0,'NONE',''));w.writeframes(bytes(48000*4*4))
    return f
one,two,three,four=[example(n) for n in ('새벽의 정원','Signal 02','Blue Signal','아침 산책')]
songs[:]=[one,two];remember();persist('test')
db.executemany('INSERT INTO tracks(path) VALUES(?)',[(str(three),),(str(four),)]);db.commit()
connect();choose(0,False);assert active and index==0
desk.nav('모든 곡');desk.render()
desk.query='signal blue';assert desk.results()==[three]
desk.query='';desk.order='곡 제목';assert len(desk.ordered(desk.database))==4
desk.enqueue(three,True);desk.enqueue(four,False)
assert songs==[one,three,two,four] and index==0
desk.edit(0,1);assert index==1 and songs[index]==one
desk.edit(0,0);assert index==0 and songs==[one,two,four]
desk.openlist('test',1);assert songs==[one,two,four] and desk.group[1]==[one,two]
desk.back();assert desk.page=='모든 곡'
desk.play_one(three);assert songs==[one,three,two,four] and index==1
desk.like(three)
desk.nav('대기열');desk.dismiss();desk.render()
assert len(desk.rowhits)==4
if '--preview' in sys.argv:desk.snapshot(Path('dist/queue.png'))
desk.edit(0,0);assert songs[index]==three and dll.get(1)
desk.mute();assert volumeSlider.get()==0
desk.mute();assert volumeSlider.get()==35
desk.step(1);assert index==1
for wid,hei in [(960,610),(1500,920)]:
    desk.c.winfo_width=lambda:wid
    desk.c.winfo_height=lambda:hei
    for page in ['홈','앨범','모든 곡','즐겨찾기','검색','대기열','재생목록','사운드','설정']:
        desk.nav(page);desk.render()
dll.stopDevice();dll.prepare(48000,2);close()
print('UX: queue, playback, list preview, search, mute and 2 window sizes OK')

