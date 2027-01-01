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
# Rename and delete a saved playlist, with the two dialogs answered here.
real_prompt,real_confirm=prompt,confirm;answers=[]
def prompt(name,note,value,parse,fn,accept='적용'):answers.append(value);fn(parse(typed))
def confirm(name,message,loud=False,single=False):answers.append((message,loud));return reply
saved=lambda:[n for n, in db.execute("SELECT name FROM lists WHERE name!='@queue' ORDER BY name")]
persist('둘째');lists();desk.nav('재생목록');desk.render()
assert [n for y,n in desk.listhits]==['test','둘째'] and 'test' in picker['values']
desk.openlist('test',1);desk.nav('홈');picker.set('test')
typed='  Morning "mix" 50% ';desk.rename_list('test')
assert answers==['test'] and saved()==['Morning "mix" 50%','둘째'] and picker.get()=='Morning "mix" 50%'
desk.back();desk.render();assert desk.group==('Morning "mix" 50%',[one,two])
for typed in ('둘째','','   ','전체','@queue'):
    try:desk.rename_list('Morning "mix" 50%');raise SystemExit('accepted '+typed)
    except Refused as reason:assert tr(str(reason),'en')!=str(reason)
typed='둘째';desk.rename_list('둘째');assert len(saved())==2
before=songs[:];reply=False;desk.delete_list('둘째');assert len(saved())==2 and answers[-1][1]
reply=True;desk.delete_list('Morning "mix" 50%')
assert saved()==['둘째'] and desk.page=='재생목록' and songs==before and one.is_file()
assert picker.get()!='Morning "mix" 50%' and not any(h[0]=='목록 보기' for h in desk.history)
desk.delete_list('둘째');desk.render();assert not saved() and not desk.listhits and db.execute("SELECT 1 FROM lists WHERE name='@queue'").fetchone()
prompt,confirm=real_prompt,real_confirm
desk.nav('모든 곡');desk.render()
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
print('UX: queue, playback, playlists, search, mute and 2 window sizes OK')

