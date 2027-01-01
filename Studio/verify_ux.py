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
# Mouse: a double click plays once, and a row of the queue can be dragged to another place.
from types import SimpleNamespace
def at(x,y,**more):return SimpleNamespace(x=x,y=y,x_root=x,y_root=y,widget=desk.c,**more)
def press(x,y,times=1):
    for n in range(times):
        (desk.double if n else desk.click)(at(x,y));desk.drop(at(x,y));desk.render()
def row(p):return next(y for y,q,i in desk.rowhits if q==p)+20
def drag(a,b):
    desk.click(at(desk.x+90,a));desk.motion(at(desk.x+90,a+(9 if b>a else -9)));desk.motion(at(desk.x+90,b));assert desk.c.find_withtag('lift')
    desk.drop(at(desk.x+90,b));desk.render();assert not desk.c.find_withtag('lift')
def menu(name):next(fn for label,fn in desk.menu_items if label.split('      ')[0]==name)();desk.dismiss_outputs();desk.render()
songs[:]=[one,two,three,four];choose(0,False);desk.nav('모든 곡');desk.render()
press(desk.x+90,row(two),2);assert songs[index]==two and dll.get(1)
press(desk.x+90,row(two));assert not dll.get(1)
desk.nav('대기열');desk.render()
press(desk.x+90,row(three),2);assert index==2 and dll.get(1)
drag(row(one),row(four)+40);assert songs==[two,three,four,one] and index==1 and dll.get(1)
drag(row(one),row(two)-30);assert songs==[one,two,three,four] and index==2
drag(row(three),row(two)-30);assert songs==[one,three,two,four] and index==1 and songs[index]==three
drag(row(two),row(two)+12);assert songs==[one,three,two,four]
# The queue can be emptied and brought back, with the track still playing.
desk.queue_menu();menu('대기열 비우기');assert songs==[three] and index==0 and dll.get(1)
desk.queue_menu();menu('이전 대기열로 되돌리기');assert songs==[one,three,two,four] and index==1 and dll.get(1)
desk.start(four,[four,one]);assert songs==[four,one] and index==0
desk.undo_queue();assert songs==[one,three,two,four] and index==1 and dll.get(1)
shuffle();desk.undo_queue();assert songs==[one,three,two,four] and index==1
# Missing files are passed over, and the place in the queue is never lost.
gone=one.with_name('gone.wav');songs[:]=[one,gone,gone,two];choose(0);desk.step(1);assert index==3 and '2' in desk.notice
songs[:]=[one,gone];choose(0);desk.step(1);assert index==0 and songs[index]==one and dll.get(1)
desk.play_at(1);assert index==0 and dll.get(1)
desk.start(gone,[gone,two,one]);assert index==1 and dll.get(1)
songs[:]=[one,gone];choose(0);dll.seek(3.99)
end=time.time()+3
while not dll.get(2) and time.time()<end:time.sleep(.02)
desk.step(1,True);assert dll.get(2) and index==0
# After the end of the queue nothing starts by itself. Play goes on with what was added.
tick();songs.append(two);desk.changed();tick();assert not dll.get(1) and index==0
desk.loop();desk.loop();tick();assert not dll.get(1);repeat.current(0);play();assert index==2 and dll.get(1)
# The engine may be one track ahead of the screen when the queue changes.
short=one.with_name('short.wav')
with wave.open(str(short),'wb') as w:w.setparams((2,2,48000,0,'NONE',''));w.writeframes(bytes(48000*2))
songs[:]=[short,two,three];choose(0);time.sleep(1);desk.enqueue(four,True);assert index==1 and songs==[short,two,four,three] and duration==4
# Music that is added brings back nothing that was taken out of the library, and a crossfade goes on.
desk.forget([three]);pick=filedialog.askopenfilenames;filedialog.askopenfilenames=lambda **k:[str(one)];add();filedialog.askopenfilenames=pick
assert one in songs and not db.execute('SELECT 1 FROM tracks WHERE path=?',(str(three),)).fetchone()
songs[:]=[one,two];fade.set('2');choose(0,False);dll.seek(3);dll.stopDevice();dll.set(7,1);dll.testRender((ct.c_float*4096)(),2048);assert fading()
ready=queued[0];desk.enqueue(three,True);desk.enqueue(four,False);assert songs==[one,two,three,four] and queued[0]==ready and fading()
shuffle();assert songs[:2]==[one,two] and queued[0]==ready;fade.set('0');connect()
# The full settings window finds the right place when a track is in the queue twice.
app.deiconify();songs[:]=[two,three,two,four];choose(2,False);refresh()
listing.selection_clear(0,'end');listing.selection_set(3);move(-1);assert index==3 and songs==[two,three,four,two];app.withdraw()
# Playlists: add, remove and reorder single tracks.
real_prompt=prompt
def prompt(name,note,value,parse,fn,accept='적용'):fn(parse('새벽 산책'))
desk.nav('모든 곡');desk.render();desk.track_menu(one,0);menu('재생목록에 추가');desk.add_to_list([one,two,one]);menu('새 재생목록')
prompt=real_prompt
assert desk.list_paths('새벽 산책')==[one,two]
desk.add_to_list([two]);menu('새벽 산책');assert desk.list_paths('새벽 산책')==[one,two]
desk.add_to_list([four,three]);menu('새벽 산책');assert desk.list_paths('새벽 산책')==[one,two,four,three]
desk.openlist('새벽 산책',1);desk.render();waiting=songs[:]
drag(row(three),row(one)-30);assert desk.list_paths('새벽 산책')==[three,one,two,four] and songs==waiting
desk.track_menu(two,2);menu('재생목록에서 빼기');assert [p for y,p,i in desk.rowhits]==[three,one,four] and two.is_file()
desk.nav('앨범');desk.render();left,top,_,_,name,ps=desk.tilehits[0];desk.right(at(left+9,top+9));assert desk.menu_title==name=='Luma Test'
menu('대기열 끝에 추가');assert songs==waiting+ps
desk.open_album(two);desk.render();assert desk.page=='앨범' and desk.group[0]=='Luma Test' and two in desk.group[1]
# Keys and the wheel.
shell.deiconify();shell.update();desk.c.focus_force();shell.update();volumeSlider.set(40)
for state in (4,6,4,6):   # with and without Caps Lock
    desk.c.event_generate('<KeyPress>',keycode=ord('M'),state=state);assert bool(volumeSlider.get())==(state==6),state
shell.withdraw();lyricWindow();lyricWindow();assert sum(w.title().endswith(tr('동기화 가사')) for w in shell.winfo_children() if isinstance(w,tk.Toplevel))==1
volumeSlider.set(40);volume(40);desk.wheel(at(desk.w-150,desk.bar+66,delta=120));assert volumeSlider.get()==42
desk.nudge(-5);assert volumeSlider.get()==37
songs[:]=[one,two];choose(1,False);desk.skip(2);assert abs(dll.get(0)-2)<.1;desk.skip(-10);assert dll.get(0)==0
# The library forgets files that are gone, never files on a drive that is not connected.
away=Path('Q:/Music/away.flac') if not Path('Q:/').exists() else None
for p in filter(None,(gone,away)):db.execute('INSERT INTO tracks(path) VALUES(?)',(str(p),))
db.commit();desk.render();count=len(desk.database)
def confirm(name,message,loud=False,single=False):answers.append((message,loud));return True
desk.tidy();confirm=real_confirm;desk.render();assert answers[-1][0].count('1곡') and answers[-1][1] and len(desk.database)==count-1 and gone not in desk.database
# A new session goes on where this one ended, paused.
volumeSlider.set(27);volume(27);repeat.current(2);choose(1,False);dll.seek(1.5);prefs.update(json.loads(json.dumps(session())))
dll.set(7,0);index=-1;volumeSlider.set(35);repeat.current(0);resume()
assert index==1 and abs(dll.get(0)-1.5)<.1 and not dll.get(1) and volumeSlider.get()==27 and repeat.current()==2
prefs.update(at=[1,str(three),1]);index=-1;resume();assert index==-1
volumeSlider.set(100);volumeSlider.config(state='disabled');assert session()['volume']==27;volumeSlider.config(state='normal');volumeSlider.set(27)
# Buttons of Windows reach the same functions.
keys=[3,2,2,1];real=dll.mediaTake;dll.mediaTake=lambda:keys.pop(0) if keys else 0
repeat.current(0);songs[:]=[one,two];choose(0);media=True;windows_media(dll.get(0),True);assert index==1 and dll.get(1) and not keys
media=False;dll.mediaTake=real
for name in ('앨범','아티스트','추가 순'):
    desk.album_order=name;desk.nav('앨범');desk.render()
for wid,hei in [(960,610),(1500,920)]:
    desk.c.winfo_width=lambda:wid
    desk.c.winfo_height=lambda:hei
    for page in ['홈','앨범','모든 곡','즐겨찾기','검색','대기열','재생목록','사운드','설정']:
        desk.nav(page);desk.render()
# One notch of the wheel always moves the albums by one row.
db.executemany('INSERT OR IGNORE INTO tracks(path) VALUES(?)',[(f'Q:/Music/{i}/1.flac',) for i in range(60)]);db.commit()
for wid in range(960,1921,60):
    desk.c.winfo_width=lambda:wid
    desk.nav('앨범');desk.render();cols=sum(t[1]==desk.tilehits[0][1] for t in desk.tilehits);names=list(desk.grouped()[0])
    for first in (cols,2*cols,cols):
        desk.wheel(at(500,300,delta=120 if first<2*cols and desk.scroll>desk.tile_step else -120));desk.render();assert desk.tilehits[0][4]==names[first][0],wid
dll.stopDevice();dll.prepare(48000,2);close()
print('UX: queue, dragging, playback, playlists, search, volume, resume and 2 window sizes OK')

