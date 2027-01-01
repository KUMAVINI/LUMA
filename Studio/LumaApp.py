from audio_api import *
from ctypes import wintypes as win
import tkinter as tk
from tkinter import ttk,filedialog,font as tkfont
from functools import lru_cache
from PIL import Image,ImageChops,ImageColor,ImageDraw,ImageFont,ImageTk,ImageOps
import sys,time,threading,subprocess,ipaddress,json,hashlib,io,unicodedata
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
def steady(ms):
    """For work that repeats for as long as LUMA runs: an error is written down, and the next round still comes."""
    def wrap(fn):
        def go(*args):
            try:fn(*args)
            except Exception:
                if test:raise
                error_report(*sys.exc_info())
            finally:shell.after(ms,go,*args)
        return go
    return wrap
import studio_server as server
import qr
import languages as i18n
from languages import tr
test='--test' in sys.argv
def only_one():
    """An event for a second start with the same library: it calls the window that is open and ends. The installer waits while the first name exists."""
    k=ct.WinDLL('kernel32',use_last_error=True);k.CreateMutexW(None,False,'LUMA.running')
    k.CreateEventW.restype=ct.c_void_p;ct.set_last_error(0)
    call=win.HANDLE(k.CreateEventW(None,False,False,'LUMA '+hashlib.sha1(str(data).lower().encode()).hexdigest()))
    if ct.get_last_error()==183:
        ct.windll.user32.AllowSetForegroundWindow(-1);k.SetEvent(call);sys.exit()
    return call
called=None if test else only_one()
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

app.minsize(1150,700)
app.withdraw()
bg='#111116'; panel='#24242d'; fg='#faf9fc'; mint='#ff795b'; sub='#aaa8b4'
# One palette for every screen: cards and pop-ups, hairlines, pills, selected items.
CARD=panel;LINE='#33333d';EDGE='#41414b';PILL='#303038';PALE='#fff7f2';DEEP='#231823';PICKED='#3b282a';BAR='#52525e'
assets=Path(__file__).with_name('design')
@lru_cache(300)
def rounded_mask(w,h,r):
    mask=Image.new('L',(4*w,4*h))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,4*w-1,4*h-1),r*4,fill=255)
    return mask.resize((w,h),Image.Resampling.LANCZOS)
@lru_cache(300)
def shape(w,h,color,back,knob=None):
    im=Image.new('RGB',(w,h),back);im.paste(color,(0,0),rounded_mask(w,h,h//2))
    if knob is not None:im.paste(fg,(knob,3),rounded_mask(h-6,h-6,(h-6)//2))
    return ImageTk.PhotoImage(im)
pill_font=tkfont.Font(family='Malgun Gothic',size=-13,weight='bold')
class Pill(tk.Button):
    """Tk button with the rounded shape used in the main window."""
    def __init__(self,parent,value,fn,light=False):
        self.light=light;self.drawn=None
        super().__init__(parent,command=fn,compound='center',bd=0,relief='flat',highlightthickness=0,padx=0,pady=0,cursor='hand2',font=pill_font,bg=parent['bg'],activebackground=parent['bg'],disabledforeground='#77757f')
        self.bind('<FocusIn>',lambda e:self.draw(True));self.bind('<FocusOut>',lambda e:self.draw(False))
        self.config(text=tr(value),fg=DEEP if light else fg,activeforeground=DEEP if light else fg)
    def configure(self,cnf=None,**kw):
        result=super().configure(cnf,**kw)
        if 'text' in kw:self.draw()
        return result
    config=configure
    def draw(self,focused=None):
        if focused is None:focused=bool(self.drawn and self.drawn[1])
        now=(self['text'],focused)
        if now==self.drawn:return
        self.drawn=now
        color=('#ffd6c6' if focused else PALE) if self.light else '#4a4a56' if focused else PILL
        super().configure(image=shape(max(44,pill_font.measure(now[0])+30),34,color,self['bg']))
style=ttk.Style(shell);style.theme_use('clam')
style.configure('TCombobox',fieldbackground=PILL,background=PILL,foreground=fg,arrowcolor=sub,bordercolor=PILL,lightcolor=PILL,darkcolor=PILL,selectbackground=PILL,selectforeground=fg,insertcolor=fg,padding=(9,5))
style.map('TCombobox',fieldbackground=[('readonly',PILL)],foreground=[('readonly',fg)],background=[('active','#44444f')],bordercolor=[('focus',BAR)],lightcolor=[('focus',PILL)],arrowcolor=[('active',fg)])
style.layout('Vertical.TScrollbar',[('Vertical.Scrollbar.trough',{'sticky':'ns','children':[('Vertical.Scrollbar.thumb',{'expand':'1','sticky':'nswe'})]})])
style.configure('Vertical.TScrollbar',troughcolor=bg,background=BAR,bordercolor=bg,lightcolor=BAR,darkcolor=BAR,gripcount=0,width=6,arrowsize=6)
style.map('Vertical.TScrollbar',background=[('disabled',bg),('active','#73737f')],lightcolor=[('disabled',bg)],darkcolor=[('disabled',bg)])
for key,value in (('background',panel),('foreground',fg),('selectBackground','#473136'),('selectForeground',mint),('borderWidth',0),('highlightThickness',0)):
    shell.option_add('*TCombobox*Listbox.'+key,value)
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
    w=Pill(parent,value,fn,primary);w.pack(side='left',padx=3);return w
def entry(parent,size=-14):
    box=tk.Frame(parent,bg=bg,highlightthickness=1,highlightbackground=EDGE)
    w=tk.Entry(box,font=('Malgun Gothic',size),bg=bg,fg=fg,insertbackground=mint,selectbackground='#5a3a36',selectforeground=fg,relief='flat',bd=0,highlightthickness=0)
    w.pack(fill='x',padx=11,pady=7);w.box=box
    w.bind('<FocusIn>',lambda e:box.config(highlightbackground=mint,highlightcolor=mint));w.bind('<FocusOut>',lambda e:box.config(highlightbackground=EDGE,highlightcolor=EDGE))
    return w
def check(parent,label,var,fn=None):
    back=parent['bg']
    w=tk.Checkbutton(parent,text=tr(label),variable=var,image=shape(34,18,'#484852',back,3),selectimage=shape(34,18,mint,back,19),compound='left',indicatoron=False,bd=0,relief='flat',offrelief='flat',highlightthickness=0,padx=4,bg=back,fg=fg,selectcolor=back,activebackground=back,activeforeground=fg,cursor='hand2')
    if fn:w.config(command=fn)
    w.pack(side='left',padx=5);return w
def scale(parent,lo,hi,v,fn):
    w=tk.Scale(parent,from_=lo,to=hi,orient='horizontal',resolution=.1,showvalue=False,highlightthickness=0,bd=0,width=6,sliderlength=12,sliderrelief='flat',bg=fg,troughcolor='#505059',activebackground=mint)
    w.set(v);w.configure(command=fn);w.pack(side='left',fill='x',expand=True,padx=8);return w
import random,sqlite3,queue as mailbox
user=ct.windll.user32
user.GetAncestor.restype=win.HWND
def frame_of(w):
    return win.HWND(user.GetAncestor(win.HWND(w.winfo_id()),2))
def dwm(hwnd,key,value):
    ct.windll.dwmapi.DwmSetWindowAttribute(hwnd,key,ct.byref(ct.c_int(value)),4)
def drop_caption(hwnd,bits=0x00c00000,tone=0x161111):
    # tone (BGR) colours the thin strip Windows keeps above a resizable window.
    style=user.GetWindowLongW(hwnd,-16)
    if style&bits:
        user.SetWindowLongW(hwnd,-16,style&~bits)
        if bits&0x40000:user.SetWindowLongW(hwnd,-20,user.GetWindowLongW(hwnd,-20)&~0x301)  # no raised dialog edge
        user.SetWindowPos(hwnd,None,0,0,0,0,0x37)
        dwm(hwnd,20,1);dwm(hwnd,35,tone)
modal=None
def owner():
    try:return app if shell.focus_get().winfo_toplevel() is app else shell
    except (AttributeError,KeyError):return shell
def sheet(name):
    """Separate window with the surface, header and close mark of the pop-ups in the main window."""
    w=tk.Toplevel(shell,bg=panel);w.withdraw();w.title('LUMA · '+name);w.owner=owner()
    head=frame(w);head.pack(fill='x')
    label=tk.Label(head,text=name,font=('Malgun Gothic',-17,'bold'),bg=panel,fg=fg,anchor='w');label.pack(side='left',padx=(20,48),pady=13)
    mark=tk.Label(head,text=chr(0xe8bb),font=('Segoe MDL2 Assets',-12),bg=panel,fg=sub,cursor='hand2',padx=12,pady=12);mark.pack(side='right',padx=8)
    mark.bind('<Enter>',lambda e:mark.config(fg=fg));mark.bind('<Leave>',lambda e:mark.config(fg=sub))
    mark.bind('<ButtonRelease-1>',lambda e:w.destroy())
    def drag_window(e):
        user.ReleaseCapture();user.PostMessageW(frame_of(w),0xa1,2,(e.x_root&65535)|((e.y_root&65535)<<16))
    for item in (head,label):item.bind('<Button-1>',drag_window)
    tk.Frame(w,bg=EDGE,height=1).pack(fill='x',padx=15)
    w.body=frame(w);w.body.pack(fill='both',expand=True,padx=20,pady=(16,18))
    w.bind('<Escape>',lambda e:w.destroy())
    return w
def shown_again(name):
    """Bring the window of this name to the front when it is open already."""
    for w in shell.winfo_children():
        if isinstance(w,tk.Toplevel) and w.title()=='LUMA · '+name:
            w.deiconify();w.lift();w.focus_force();return True
def present(w,target=None,hold=False,fixed=True):
    global modal
    w.attributes('-alpha',0);w.update_idletasks()
    a,b=w.winfo_reqwidth(),w.winfo_reqheight();o=w.owner
    if hold and o.winfo_viewable():w.transient(o)
    w.deiconify();w.update_idletasks()
    hwnd=frame_of(w);bits=0x00c40000 if fixed else 0x00c00000
    drop_caption(hwnd,bits,0x2d2424);dwm(hwnd,33,2);dwm(hwnd,34,0x5c5050)
    for event in ('<Map>','<Configure>'):w.bind(event,lambda e:drop_caption(frame_of(w),bits,0x2d2424) if e.widget is w else None,add='+')
    w.geometry(f'{a}x{b}+{o.winfo_rootx()+(o.winfo_width()-a)//2}+{o.winfo_rooty()+(o.winfo_height()-b)//2}')
    w.minsize(a,b)
    if fixed:w.maxsize(a,b)
    w.update_idletasks();w.attributes('-alpha',1)
    if hold:
        modal=w;w.grab_set()
    (target or w).focus_force()
def confirm(name,message,loud=False,single=False):
    """Question in the house style. Loud output warnings start on the safe answer."""
    w=sheet(tr(name));answer=[]
    tk.Label(w.body,text=tr(message),font=('Malgun Gothic',-14),bg=panel,fg=fg,justify='left',anchor='w',wraplength=390).pack(fill='x')
    r=frame(w.body);r.pack(fill='x',pady=(22,0))
    def reply(v):
        answer.append(v);w.destroy()
    yes=Pill(r,'확인' if single else '예',lambda:reply(True),True);yes.pack(side='right')
    no=yes
    if not single:
        no=Pill(r,'아니요',lambda:reply(False));no.pack(side='right',padx=8)
    picked=no if loud else yes
    def pick(b):
        nonlocal picked
        picked=b
        for other in (yes,no):other.draw(other is b)
    w.bind('<Left>',lambda e:pick(no));w.bind('<Right>',lambda e:pick(yes))
    w.bind('<Tab>',lambda e:(pick(yes if picked is no else no),'break')[1])
    for key in ('<Return>','<space>'):w.bind(key,lambda e:picked.invoke())
    pick(picked);present(w,None,True);shell.wait_window(w)
    return bool(answer and answer[0])
def inform(name,message):confirm(name,message,single=True)
class Refused(ValueError):
    """Input that cannot be used, with a reason to show."""
def prompt(name,note,value,parse,fn,accept='적용'):
    """One text field. parse raises ValueError for input that cannot be used, Refused to say why."""
    w=sheet(name)
    hint=tk.Label(w.body,text=note,font=('Malgun Gothic',-13),bg=panel,fg=sub,anchor='w');hint.pack(fill='x')
    ent=entry(w.body,-19);ent.config(width=25);ent.box.pack(fill='x',pady=(8,0));ent.insert(0,value);ent.select_range(0,'end')
    def paint(back,edge):
        ent.config(bg=back);ent.box.config(bg=back,highlightbackground=edge,highlightcolor=edge)
    def submit(*args):
        try:v=parse(ent.get())
        except ValueError as err:
            paint('#4a2730','#e0566a')
            if isinstance(err,Refused):hint.config(text=tr(str(err)),fg='#ff8f9c')
            return
        w.destroy();fn(v)
    ent.bind('<Key>',lambda e:(paint(bg,mint),hint.config(text=note,fg=sub)) if e.keysym!='Return' else None)
    r=frame(w.body);r.pack(fill='x',pady=(18,0))
    Pill(r,accept,submit,True).pack(side='right');Pill(r,'취소',w.destroy).pack(side='right',padx=8)
    w.bind('<Return>',submit);present(w,ent,True)
def reader(name,content,width,height):
    w=sheet(name)
    bar=ttk.Scrollbar(w.body);bar.pack(side='right',fill='y',padx=(6,0))
    t=tk.Text(w.body,width=width,height=height,wrap='word',font=('Malgun Gothic',-13),bg=bg,fg=fg,bd=0,highlightthickness=0,padx=18,pady=14,spacing1=2,selectbackground='#5a3a36',yscrollcommand=bar.set)
    t.pack(fill='both',expand=True);bar.config(command=t.yview);t.insert('end',content);t.config(state='disabled')
    present(w,t,fixed=False)
db=sqlite3.connect(':memory:' if test else str((data/'music.db')))
db.executescript("""CREATE TABLE IF NOT EXISTS tracks(path TEXT PRIMARY KEY,fav INTEGER DEFAULT 0,plays INTEGER DEFAULT 0,last REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS lists(name TEXT PRIMARY KEY,items TEXT);
CREATE TABLE IF NOT EXISTS details(path TEXT PRIMARY KEY,stamp INTEGER,tags TEXT);""")
favorites={Path(p) for p, in db.execute('SELECT path FROM tracks WHERE fav')}
def persist(name='@queue',items=None):
    try:
        db.execute('INSERT OR REPLACE INTO lists VALUES(?,?)',(name,json.dumps(list(map(str,songs if items is None else items)))))
        db.commit()
    except sqlite3.Error:
        if name!='@queue':raise   # the queue is stored again at its next change
def remember(added=None):
    """Put tracks into the library: the given ones, or the whole queue."""
    db.executemany('INSERT OR IGNORE INTO tracks(path) VALUES(?)',[(str(p),) for p in (songs if added is None else added)])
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
def list_name(value):
    value=value.strip()
    if not value:raise Refused('이름을 입력하세요')
    if value in ('전체','최근','즐겨찾기','@queue'):raise Refused('사용할 수 없는 이름입니다')
    return value
def save_list():
    def store(name):
        if db.execute('SELECT 1 FROM lists WHERE name=?',(name,)).fetchone() and not confirm('목록 저장',tr(f'{name} 목록을 덮어쓸까요?')):return
        persist(name);lists();desk.notify('재생목록을 저장했습니다')
    prompt(tr('목록 저장'),tr('목록 이름'),'',list_name,store,'저장')
def lists():
    picker['values']=[tr(n) for n in ['전체','최근','즐겨찾기']]+[s for s, in db.execute("SELECT name FROM lists WHERE name!='@queue'")]
def star():
    follow()
    if index>=0:desk.like(songs[index])
def shuffle():
    global index
    follow()
    if 'desk' in globals():desk.keep()
    first=ahead();rest=songs[first:]
    random.shuffle(rest);songs[first:]=rest
    if 'desk' in globals():desk.notify(f'남은 {len(rest)}곡을 섞었습니다')
    refresh();persist();queue()
def logplay():
    if index<0:return
    try:db.execute('UPDATE tracks SET plays=plays+1,last=? WHERE path=?',(time.time(),str(songs[index])));db.commit()
    except sqlite3.Error:pass   # music matters more than the count
settings=data/'studio.json'

try: prefs=json.loads(settings.read_text())
except Exception:prefs={}
songs=[];index=-1;duration=0;active=False;drag=False;remote={}
top=row(app)
logo=Image.new('RGB',(28,28),bg);mark=Image.open(assets/'mark.png').convert('RGBA').resize((28,28),Image.Resampling.LANCZOS);logo.paste(mark,(0,0),mark)
logo=ImageTk.PhotoImage(logo);tk.Label(top,image=logo,bg=bg).pack(side='left',padx=(8,10))
tk.Label(top,text='고급 오디오 설정',bg=bg,fg=fg,font=('Malgun Gothic',-20,'bold')).pack(side='left',padx=(0,18),pady=6)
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
            check(custom,name,var,layout)
    boxes=[library,deck,dsp]
    if m==3 and flags[2].get():boxes.reverse()
    for box in boxes:
        if box==library and (m==1 or m==3 and not flags[0].get()):continue
        if box==dsp and (m<2 or m==3 and not flags[1].get()):continue
        box.pack(side='left',expand=True,fill='both',padx=5)
mode.bind('<<ComboboxSelected>>',layout)
text(library,'라이브러리',12)
search=entry(library)
search.box.pack(fill='x',padx=12)
listing=tk.Listbox(library,bg=panel,fg=fg,selectbackground='#473136',selectforeground=mint,bd=0,highlightthickness=0,width=25,activestyle='none')
listing.pack(fill='both',expand=True,padx=12,pady=8)
visible=[]
import wave
dll.metadata.argtypes=[P];dll.metadata.restype=P
dll.endpoint.argtypes=[I,D];dll.endpoint.restype=D
# Tags are kept in the database. Reading them takes some milliseconds per file, so a thread of its own does it.
def split_tags(row):return (row.split('\t')+['']*5)[:5]
known={p:(stamp,split_tags(row)) for p,stamp,row in db.execute('SELECT path,stamp,tags FROM details')}
unread=dict.fromkeys(map(Path,known));unread_more=threading.Event();fresh=mailbox.SimpleQueue()   # known files are looked at once, they may have changed
def tags(p):
    """Title, artist, album, genre, year. Empty until the file has been read."""
    found=known.get(str(p))
    if found:return found[1]
    unread.pop(p,None);unread[p]=None;unread_more.set()   # the latest request is read first: it is on the screen
    return ['']*5
def examine(p):
    """Path, time of change and tags of a file, or None when nothing is new."""
    try:stamp=p.stat().st_mtime_ns
    except OSError:return None if str(p) in known else (p,0,'')
    if known.get(str(p),(0,))[0]==stamp:return None
    row=dll.metadata(str(p));return p,stamp if row else 0,row
def learn(p):
    """Read the tags at once, for the track that starts now."""
    if known.get(str(p),(0,))[0]:return
    found=examine(p)
    if found:known[str(p)]=(found[1],split_tags(found[2]));fresh.put(found)
def read_tags():
    while True:
        try:p=unread.popitem()[0]
        except KeyError:unread_more.wait();unread_more.clear();continue
        found=examine(p)
        if found:fresh.put(found)
def store_tags():
    global shared,media_track
    found=[]
    while not fresh.empty():found.append(fresh.get())
    if not found:return
    changed={p for p,stamp,row in found if known.get(str(p),(0,None))[1]!=split_tags(row)}
    known.update((str(p),(stamp,split_tags(row))) for p,stamp,row in found)
    if changed:
        Desk.search_key.cache_clear();shared=None
        if 0<=index<len(songs) and songs[index] in changed:title.config(text=desc(songs[index]));media_track=None
        if not unread:refresh()
    db.executemany('INSERT OR REPLACE INTO details VALUES(?,?,?)',[(str(p),stamp,row) for p,stamp,row in found if stamp]);db.commit()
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
        inform('DAC','선택한 출력의 하드웨어 볼륨 제어가 지원되지 않습니다.');return
    def change(value):
        if dll.endpoint(n,round(value)/100)<0:inform('DAC','변경 실패')
    desk.number('하드웨어 볼륨',round(v*100),0,100,change,tr('장치 전체에 적용됩니다 (%)'))
def switch():
    global index
    if direct.get():
        if not confirm('PCM Direct','16/24비트 PCM WAV 및 지원 DAC의 DSF DoP 전용입니다. DSP와 볼륨을 우회해 최대 레벨로 출력합니다. 앰프를 낮췄나요?',True):
            direct.set(False);return
        exclusive.set(True);auto.set(True);multi.set(True)
    dll.set(7,0);dll.unqueue()
    if index>=0:
        if not choose(index,False):index=-1;desk.explain()
    elif actual_bits:open_device(48000,2)
def remote_cmd(cmd):
    global index
    if isinstance(cmd,tuple) and cmd[0] in ('like','unlike'):   # also for a track that plays on the phone
        p=track_paths.get(cmd[1])
        if p and (p in favorites)!=(cmd[0]=='like'):desk.like(p)
        return
    if (direct.get() or actual_bits) and cmd!='pause':return
    if type(cmd)==int:
        cmd+=shared_from
        if 0<=cmd<len(songs) and not direct.get():desk.play_at(cmd)
    elif isinstance(cmd,tuple):
        name,value=cmd
        if name=='seek':
            if duration>0:dll.seek(value*duration)
        elif name=='volume':
            if volumeSlider['state']!='disabled':volumeSlider.set(value);volume(value)
        elif name in ('up','down','drop'):desk.edit(value+shared_from,{'up':-1,'down':1,'drop':0}[name])
        elif name=='take':   # the phone hands over what it was playing
            ids,i,pos=value;paths=[track_paths.get(k) for k in ids]
            if None in paths:return
            n=len(paths);at=0   # a phone knows only a part of a long queue, the rest stays
            if len(songs)>1500:at=next((a for a in range(len(songs)-n+1) if songs[a]==paths[0] and songs[a:a+n]==paths),0)
            if paths!=songs[at:at+n] or len(songs)<=1500 and n!=len(songs):
                desk.keep();dll.set(7,0);dll.unqueue();songs[:]=paths;persist();index=-1;at=0
            if choose(at+i,False):dll.seek(min(pos,max(0,duration-1)));play()
            else:desk.explain()
        else:
            p=track_paths.get(value)
            if p is None:return
            if name=='play_album':
                ps=[q for q in reversed(desk.database) if album_of(q)==album_of(p)]
                if ps:desk.start(ps[0],ps)
            elif name=='play_track':desk.play_one(p)
            else:desk.enqueue(p,name=='queue_next')
    elif cmd=='star':star()
    elif cmd=='shuffle':shuffle()
    elif cmd=='repeat':desk.loop()
    elif cmd=='mute':desk.mute()
    elif cmd=='back':dll.seek(max(0,dll.get(0)-10))
    elif cmd=='forward':dll.seek(min(duration,dll.get(0)+10))
    else:
        {'play':play,'pause':lambda:dll.set(7,0),'next':lambda:desk.step(1),'prev':lambda:desk.step(-1),'ab':ab,'toggle':irbtn.invoke}[cmd]()
# Phone view: short ids stand for file paths, which never leave this PC.
track_paths={}
@lru_cache(maxsize=50000)
def track_id(p):
    key=hashlib.sha1(str(p).encode('utf-8','replace')).hexdigest()[:12]
    track_paths[key]=p;return key
def album_of(p):return tags(p)[2] or p.parent.name,p.parent
def track_row(p):return [track_id(p),tags(p)[0] or p.stem,tags(p)[1] or p.parent.name,album_of(p)[0],p.suffix.lower(),p in favorites]
shared=None;shared_rows=[];shared_rev=0;shared_from=0
def remote_state(running):
    global shared,shared_rows,shared_rev,shared_from
    # The phone gets up to 1500 tracks of the queue. In a longer one they move along with the current track.
    last=max(0,len(songs)-1500)
    if not shared_from<=max(0,index)<shared_from+1450:shared_from=max(0,index-700)
    shared_from=min(shared_from,last);now=songs[shared_from:shared_from+1500],len(favorites)
    if now!=shared:
        shared=now;shared_rows=[track_row(p) for p in now[0]];shared_rev+=1
    p=songs[index] if 0<=index<len(songs) else None
    def both(make):
        before=i18n.lang;said={}
        try:
            for i18n.lang in ('ko','en'):said[i18n.lang]=make()
        finally:i18n.lang=before
        return said
    fixedout=bool(actual_bits) or volumeSlider['state']=='disabled'
    row=track_row(p) if p else ['']*4
    return dict(rev=shared_rev,queue=shared_rows,index=index-shared_from if index>=0 else -1,art=row[0],title=row[1],artist=row[2],album=row[3],
        playing=bool(running),pos=round(dll.get(0),2),duration=round(max(0,duration),2),volume=None if fixedout else round(volumeSlider.get()),
        fav=p in favorites,repeat=repeat.current(),dsp=not bypass,ir=wet if loadedIR else None,direct=bool(direct.get() or actual_bits),
        color=desk.signal_color(),chain=both(lambda:[[tr(label),value] for label,value in desk.signal_chain()]),
        tracks=len(desk.database),likes=len(favorites),tagged=len(known),notice=both(lambda:tr(desk.notice_key)) if desk.notice else None,
        language=i18n.lang,connected=active)
def remote_answers():
    for want in server.take(4):
        if want[0]=='library':
            groups={};rows=[]
            for p in desk.database[:20000]:
                rows.append(track_row(p)+[groups.setdefault(album_of(p),len(groups))])
            server.answer(want,json.dumps(rows))
        elif want[0]=='file':
            p=track_paths.get(want[1]);server.answer(want,str(p) if p and p.suffix.lower() in server.AUDIO else '')
        elif want[1] in track_paths:
            out=io.BytesIO();picture(track_paths[want[1]],int(want[2])).save(out,'JPEG',quality=88)
            server.answer(want,out.getvalue())
        else:server.answer(want,b'')


def refresh(*args):
    if app.state()=='withdrawn':return
    listing.delete(0,'end');visible.clear()
    for i,p in enumerate(songs):
        if search.get().casefold() in (str(p)+' '+desc(p)).casefold():
            visible.append(i);listing.insert('end',('♥ ' if p in favorites else '')+f'{i+1:02}   {desc(p)}')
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
    songs.extend(added);remember(unique);refresh();queue()
    desk.notify(f'{len(added)}곡 추가  ·  중복 {len(unique)-len(added)}곡 제외')
    if index<0 and songs and not direct.get():choose(0,False)
    return True
button(top,'＋ 음악',add,True);button(top,'폴더',lambda:add(True))
text(deck,'재생 중',12)
art=tk.Canvas(deck,width=245,height=162,bg=panel,highlightthickness=0);art.pack(pady=6)
blank=Image.new('RGB',(160,160),panel);blank.paste(Image.open(assets/'sleeve.png').convert('RGB').crop((105,90,695,680)).resize((160,160)),(0,0),rounded_mask(160,160,10))
blank=ImageTk.PhotoImage(blank);art.create_image(122,81,image=blank)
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
def playable(p):
    """Whether p can be opened now. DSF needs Direct and a question to the listener, so it never starts by itself."""
    return p.suffix.lower()!='.dsf' and p.is_file() and probe(p)[0]>0
def fading():
    """Whether a crossfade has begun, so that the next track can already be heard."""
    return bool(index>=0 and queued and dll.get(11))
def ahead():
    """The place for what is to be played next."""
    return index+1+(fading() and queued[1]==index+1)
def nextindex():
    if index<0 or songs[index].suffix.lower()=='.dsf':return -1
    if repeat.current()==1 and not fading():return index
    if index+1<len(songs):return index+1 if songs[index+1].suffix.lower()!='.dsf' else -1
    return 0 if repeat.current()==2 else -1
def follow():
    """Take over a change to the next track that the engine has already made."""
    global tag,index,duration,sourceformat
    t=int(dll.get(4))
    if index<0 or not queued or t!=queued[0] or tag==t:return False
    places=[k for k,p in enumerate(songs) if p==queued[2]]
    if not places:return False
    tag=t;index=min(places,key=lambda k:abs(k-queued[1]));duration=dll.get(5);learn(songs[index]);refresh();logplay()
    f=probe(songs[index]);sourceformat=f'{f[0]} Hz / {f[1]}ch'
    cover();title.config(text=desc(songs[index]));pathinfo();queue()
    return True
def queue():
    """Open the next track ahead of time. When it is open already it stays open, so a crossfade is not cut off."""
    global queued,serial
    if follow():return
    j=nextindex();ms=int(float(fade.get())*1000)
    if queued and j>=0 and int(dll.get(10))==queued[0] and songs[j]==queued[2] and (ms==queued[3] or fading()):
        queued=(queued[0],j,*queued[2:]);return
    dll.unqueue();queued=None
    if j<0 or not active or songs[j].suffix.lower()=='.dsf' or (actual_bits and bits(songs[j])!=actual_bits):return
    f=probe(songs[j])
    if target(f)!=(rate,channels) or not f[0]:return
    serial+=1
    if dll.preload(str(songs[j]),serial,ms):queued=(serial,j,songs[j],ms)
def target(f):
    if direct.get():return f
    return (f[0] if auto.get() else 48000,max(2,f[1]) if multi.get() else 2)
trouble=''   # why the track chosen last cannot be played
def refuse(why):
    global trouble
    trouble=why;status.config(text=tr(why))
    if index<0:title.config(text=tr(why))
    return False
def spot():return index,dll.get(0),bool(dll.get(1))
def go_back(i,at,played):
    """Return to the track that played before one that could not be opened."""
    if not 0<=i<len(songs):return
    if i!=index:
        if not choose(i,False,False):return
        dll.seek(at)
    if played:dll.set(7,1)
def choose(i,start=True,back=True):
    """Load track i and say whether it can be played. If not, the one before goes on."""
    global index,duration,active,tag,sourceformat,trouble
    if not 0<=i<len(songs):return False
    trouble='';p=songs[i];f=probe(p);r,c=target(f);dsd=p.suffix.lower()=='.dsf';wanted=bits(p) if direct.get() else 0
    if not f[0] or c>8:return refuse('파일 또는 채널 형식 오류')
    if dsd and not direct.get():return refuse('DSF는 DoP 호환 DAC에서만 Direct로 선택하세요')
    if direct.get() and not wanted:return refuse('Direct · 16/24비트 PCM WAV만 가능합니다. Direct를 꺼 주세요.')
    if lost and not active and not reopen():return refuse(LOST)
    if dsd:
        if not confirm('DSD over PCM',f'{device.get()} · {r}Hz 24bit DoP 지원을 확인했나요? 미지원 장치에서는 잡음이 발생합니다.',True):return False
        active=False
    before=spot();dll.set(7,0);why=''
    if ((rate,channels,actual_bits)!=(r,c,wanted) or not active) and not open_device(r,c,wanted):why=status['text']
    else:
        length=dll.track(str(p))
        if length<0:why='파일을 디코딩할 수 없습니다'
    if why:
        if back:go_back(*before)
        return refuse(why)
    duration=length;sourceformat=f'DSF {r*16} → DoP' if dsd else f'{f[0]} Hz / {f[1]}ch'
    tag=0;index=i;learn(p);refresh()
    cover();title.config(text=desc(p));pathinfo();queue()
    if start:play()
    return True
def play():
    if index<0:
        if songs:choose(0)
        return
    if lost and not active and not reopen():desk.notify(LOST);return
    if not active or bool(actual_bits)!=direct.get():return
    if dll.get(2):   # the queue had ended
        later=[*range(index+1,len(songs)),*range(index if repeat.current()==2 else 0)] if repeat.current()!=1 else []
        j=next((j for j in later[:300] if playable(songs[j])),None)
        if j is not None:choose(j);return
        dll.seek(0);queue()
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
text(dsp,'DSP',12)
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
text(dsp,'컨볼루션',12)
def loadir():
    global loadedIR
    p=filedialog.askopenfilename(filetypes=[('Filter','*.wav *.cfg *.zip')])
    if not p:return
    try:result=package(p,rate,channels)
    except Exception as err:inform('IR',str(err));return
    ir.config(text=tr(result));loadedIR=p;irbtn.config(state='normal');pathinfo()
r=row(dsp);button(r,'WAV · CFG · ZIP',loadir);irbtn=button(r,'IR 켜짐',toggle);irbtn.config(state='disabled')
ir=text(dsp,'원본 필터 이득 적용',9,sub);ir.config(wraplength=245)
status=text(app,'장치 선택',10,sub)
out=row(app)
device=ttk.Combobox(out,state='readonly',width=28);device.pack(side='left',padx=4)
exclusive=tk.BooleanVar();auto=tk.BooleanVar(value=True);multi=tk.BooleanVar()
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

LOST='출력 장치 연결이 끊어졌습니다'
lost=None;silent=0   # the output whose stream ended by itself, and for how many rounds
def reopen():
    """Open the lost output again when it is there. The track stays at its place."""
    global active,lost
    active=False
    if not scan() or lost not in output_ids:return False
    i=output_ids.index(lost)
    if not dll.output(i-1,int(actual_ex)):return False
    active=True;lost=None;device.current(i);pathinfo();return True
def watch_output():
    """A stream ends by itself when its device is unplugged or Windows changes its format."""
    global lost,silent
    if active:
        lost=None;silent=silent+1 if dll.get(9) else 0
        if silent<12:return   # Windows may just be moving to another default output
        silent=0;lost=current_id;played=bool(dll.get(1));dll.set(7,0)
        if not reopen():status.config(text=tr(LOST));desk.notify(LOST)
        elif played:dll.set(7,1)
    elif lost:
        silent+=1
        if silent%25==0 and reopen():desk.notify('출력 장치가 다시 연결되었습니다')
used=(True,False)  # source rate and multichannel choices behind the open stream
def open_device(r,c,wanted=0):
    global actual_bits,current_id,used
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
    used=(auto.get(),multi.get())
    dll.set(10,float(delay.get()));pathinfo();return True
def connect():
    i=index;at=dll.get(0);was=dll.get(1)
    r,c=target(probe(songs[i])) if i>=0 else (48000,2)
    if direct.get() and i>=0 and not bits(songs[i]):return
    if open_device(r,c,bits(songs[i]) if direct.get() and i>=0 else 0) and i>=0 and choose(i,False):
        dll.seek(at)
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
    reader(tr('지원 형식')+'  ·  '+device.get(),('WASAPI · Reported formats / EX exclusive\n' if i18n.lang=='en' else 'WASAPI · 드라이버 보고 형식 / EX 독점\n')+(dll.formats(device.current()-1).decode() or tr('정보 없음')),62,20)
device.bind('<<ComboboxSelected>>',profile)
button(out,'적용',apply,True);button(out,'검색',scan);button(out,'지원 형식',showformats)
options=row(app)
repeat=combo(options,['반복 없음','한 곡','전체 반복'])
def caption(r,s):tk.Label(r,text=tr(s),bg=r['bg'],fg=sub).pack(side='left')
caption(options,' 페이드 s');fade=combo(options,['0','0.5','1','2','3','5','8'],4)
caption(options,' 시작 지연 ms');delay=combo(options,['0','100','250','500','1000','2000'],5)
for v in (fade,repeat):v.bind('<<ComboboxSelected>>',lambda _:queue())
button(options,'셔플',shuffle);button(options,'♥',star)
def removeIR():
    global loadedIR
    dll.beginIR();dll.commitIR();loadedIR='';ir.config(text=tr('필터 없음'));irbtn.config(state='disabled');pathinfo()
button(options,'IR 제거',removeIR)
def fixed():
    if confirm('고정 볼륨','100% 출력으로 전환합니다. 앰프 볼륨을 낮췄나요?',True):
        volumeSlider.set(100);volume(100);volumeSlider.config(state='disabled')
button(options,'고정 100%',fixed);button(options,'가변',lambda:volumeSlider.config(state='normal'))
picker=ttk.Combobox(library,state='readonly',width=15);picker.pack(fill='x',padx=10,pady=4,before=search.box);picker.set('저장 목록 / 기록');lists()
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
    except Exception:inform('EQ','잘못된 설정 파일');return
    cross.set(data['cross']);dll.set(11,cross.get()/100);sliders[0].set(data['pre'])
    bands[:]=bs
    for i,b in enumerate(bands):
        dll.bandConfig(i,*b)
        if i<5:sliders[i+1].set(b[1]);labels[i+1].config(text=f'{b[0]:g} Hz')
def advanced():
    app.withdraw();shell.deiconify();shell.lift();desk.module='파라메트릭 EQ';desk.nav('사운드')
button(options,'EQ / 채널',advanced,True)
check(options,'Direct',direct,switch)
button(options,'DAC 볼륨',hardware)

signed_out=False
TAILSCALE=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Tailscale'
TAILSCALE_PAGE='https://tailscale.com/download'
def tailnet():
    ip=subprocess.check_output([str(TAILSCALE/'tailscale.exe'),'ip','-4'],text=True,timeout=4,creationflags=subprocess.CREATE_NO_WINDOW).strip()
    if ipaddress.ip_address(ip) not in ipaddress.ip_network('100.64.0.0/10'):raise ValueError
    return ip
def link(kind):
    """Start the phone remote on the local network ('wifi') or on Tailscale. Both may run at once."""
    global signed_out
    if kind in remote:return
    if kind=='wifi':
        ip=server.home_address()
        if not ip:desk.notify('연결된 Wi-Fi나 유선 네트워크가 없습니다');return
    else:
        try:ip=tailnet();signed_out=False
        except Exception:
            signed_out=True
            desk.notify('Tailscale에 로그인되어 있지 않거나 연결이 꺼져 있습니다' if (TAILSCALE/'tailscale.exe').is_file() else 'Tailscale이 설치되어 있지 않습니다')
            return
    try:relay=server.server(ip,True)
    except OSError:desk.notify('원격 제어를 켤 수 없습니다. 다른 LUMA가 이미 켜져 있는지 확인하세요');return
    remote[kind]=relay;threading.Thread(target=relay.serve_forever,args=(.1,),daemon=True).start();desk.request()
def unlink(kind):
    relay=remote.pop(kind);relay.shutdown();relay.server_close();desk.notify('원격 제어를 껐습니다')
def link_url(kind):return 'http://%s:%d/#'%remote[kind].server_address+server.pin
def open_tailscale(get=False):
    try:os.startfile(TAILSCALE_PAGE if get else TAILSCALE/'tailscale-ipn.exe')
    except OSError:desk.copy_path(TAILSCALE_PAGE)
button(top,'원격 제어',lambda:desk.show_remote())
main.pack(fill='both',expand=True,padx=9,pady=8)
def stamp(x):return f'{int(x)//60:02}:{int(x)%60:02}'
import re
dll.artwork.argtypes=[P,ct.c_void_p,I]
lyric_rows=[]
def cover():
    global lyric_rows
    art.delete('photo');lyric_rows=[];art.photo=None
    if index<0:return
    p=songs[index];plate=Image.new('RGB',(160,160),panel);plate.paste(thumb(p,160),(0,0),rounded_mask(160,160,10))
    art.photo=ImageTk.PhotoImage(plate);art.create_image(122,81,image=art.photo,tags='photo')
    lrc=p.with_suffix('.lrc')
    try:lines=lrc.read_text(encoding='utf-8-sig',errors='replace').splitlines() if lrc.is_file() and lrc.stat().st_size<2**20 else []
    except OSError:lines=[]   # held by another program
    for line in lines:
        for m,sec in re.findall(r'\[(\d{1,3}):(\d{1,2}(?:\.\d+)?)\]',line):
            lyric_rows.append((int(m)*60+float(sec),line.split(']')[-1]))
    lyric_rows.sort()
def lyricWindow():
    if shown_again(tr('동기화 가사')):return
    w=sheet(tr('동기화 가사'))
    name=tk.Label(w.body,font=('Malgun Gothic',-13),bg=panel,fg=sub);name.pack(fill='x')
    line=tk.Label(w.body,width=36,height=4,font=('Malgun Gothic',-20,'bold'),bg=panel,wraplength=460);line.pack(fill='both',expand=True)
    shown=None
    def sync():
        nonlocal shown
        if not w.winfo_exists():return
        t=dll.get(0);p=songs[index] if 0<=index<len(songs) else None
        words=next((s for x,s in reversed(lyric_rows) if x<=t),'…') if lyric_rows else tr('같은 이름의 UTF-8 .lrc 파일이 필요합니다.')
        now=(tags(p)[0] or p.stem if p else tr('재생 중인 곡 없음'),words,bool(lyric_rows))
        if now!=shown:
            shown=now;name.config(text=now[0])
            line.config(text=words,fg=fg if lyric_rows else sub,font=('Malgun Gothic',-20 if lyric_rows else -15,'bold'),height=4 if lyric_rows else 5)
        w.after(150,sync)
    sync();present(w,fixed=False)
def mini():
    if shown_again(tr('미니 플레이어')):return
    w=sheet(tr('미니 플레이어'));w.attributes('-topmost',True)
    c=tk.Canvas(w.body,width=340,height=126,bg=panel,highlightthickness=0);c.pack()
    spots=[(74,lambda:desk.step(-1)),(134,lambda:desk.toggle()),(194,lambda:desk.step(1)),(262,star)]
    shown=None
    def at(x,y):return next((fn for xx,fn in spots if abs(x-xx)<26 and y>72),None)
    def press_mini(e):
        fn=at(e.x,e.y)
        if fn:fn()
    c.bind('<Button-1>',press_mini);c.bind('<Motion>',lambda e:c.config(cursor='hand2' if at(e.x,e.y) else ''))
    def sync():
        nonlocal shown
        if not w.winfo_exists():return
        p=songs[index] if 0<=index<len(songs) else None
        now=(p,bool(dll.get(1)),p in favorites,i18n.lang)
        if now!=shown:
            shown=now;desk.paint_mini(c,p,now[1])
        w.after(200,sync)
    sync();present(w)
def move(delta):
    global index
    follow()
    if not listing.curselection():return
    i=visible[listing.curselection()[0]];j=i+delta
    if not 0<=j<len(songs):return
    if delta:
        songs[i],songs[j]=songs[j],songs[i]
        index=j if index==i else i if index==j else index
    else:
        if i==index:
            dll.set(7,0);index=-1;title.config(text=tr('곡을 선택하세요'));cover()
        songs.pop(i);index-=i<index
    persist();refresh();queue()
    if i+delta in visible:
        listing.selection_clear(0,'end');listing.selection_set(visible.index(i+delta))
def backup():
    f=filedialog.asksaveasfilename(defaultextension='.db')
    if f and Path(f).resolve()!=(globals()['data']/'music.db').resolve():
        targetdb=sqlite3.connect(f);db.backup(targetdb);targetdb.close()
def focus():
    w=sheet(tr('라이브러리 필터'))
    fields=[]
    for label in ['곡','아티스트','앨범','장르','연도','파일 경로']:
        r=frame(w.body);r.pack(fill='x',pady=4);caption(r,label);x=entry(r);x.config(width=32);x.box.pack(side='right');fields.append(x)
    def submit():
        global index
        filt=[x.get().casefold() for x in fields]
        allpaths=[Path(p) for p, in db.execute('SELECT path FROM tracks')]
        result=[p for p in allpaths if all(a in b.casefold() for a,b in zip(filt,tags(p)+[str(p)]))]
        if result:
            dll.set(7,0);index=-1;cover();songs[:]=result;search.delete(0,'end');refresh();persist();title.config(text=tr('곡을 선택하세요'));w.destroy()
        else:inform('검색','일치하는 곡이 없습니다.')
    r=frame(w.body);r.pack(fill='x',pady=(16,0));Pill(r,'대기열에 검색 결과 열기',submit,True).pack(side='right')
    w.bind('<Return>',lambda e:submit());present(w,fields[0])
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
@steady(2000)
def collect():
    if not inbox.empty():
        files=inbox.get()
        known={Path(x) for x, in db.execute('SELECT path FROM tracks')}
        new=files-known
        if new:
            db.executemany('INSERT OR IGNORE INTO tracks(path) VALUES(?)',[(str(p),) for p in sorted(new)]);db.commit()
            picker.set(tr('전체 · 새 곡 '+str(len(new))))
            if 'desk' in globals():desk.notify(f'{len(new)}곡을 라이브러리에 추가했습니다')
def watch():
    folder=filedialog.askdirectory()
    if folder and folder not in watchdirs:watchdirs.append(folder);save_settings()
def fullscreen(*a):app.attributes('-fullscreen',not app.attributes('-fullscreen'))
def key(e):
    if e.widget.winfo_class() in ('Entry','TCombobox','Button'):return
    go.invoke();return 'break'
app.bind('<space>',key);app.bind('<F11>',fullscreen);app.bind('<Escape>',lambda _:app.attributes('-fullscreen',False))
for letter in 'fF':app.bind(f'<Control-{letter}>',lambda _:search.focus_set())
app.bind('<Control-Right>',lambda _:choose(index+1));app.bind('<Control-Left>',lambda _:choose(index-1))
menus=frame(app,bg);menus.pack(fill='x',padx=10,pady=3,after=top)
def drop_menu(m,b):m.tk_popup(b.winfo_rootx(),b.winfo_rooty()+b.winfo_height()+4)
for name,items in [
 ('라이브러리',[('태그 필터',focus),('폴더 자동 수집 추가',watch),('자동 수집 중지',watchdirs.clear),('DB 백업',backup)]),
 ('대기열',[('위로',lambda:move(-1)),('아래로',lambda:move(1)),('목록에서 제거',lambda:move(0))]),
 ('화면',[('미니 플레이어',mini),('전체 화면   F11',fullscreen),('동기화 가사',lyricWindow)]),
 ('DSP',[('EQ 편집',advanced),('EQ 저장',saveeq),('EQ 열기',loadeq),('IR 열기',loadir)])]:
    m=tk.Menu(menus,tearoff=0,bg=panel,fg=fg,activebackground='#473136',activeforeground=mint,bd=0,relief='flat',font=('Malgun Gothic',-14))
    b=button(menus,name,None);b.config(command=lambda m=m,b=b:drop_menu(m,b))
    for label,fn in items:m.add_command(label=label,command=fn)
if not test:
    threading.Thread(target=monitor,daemon=True).start();collect()


@steady(120)
def tick():
    global tag_time
    follow();watch_output()
    if called and ct.windll.kernel32.WaitForSingleObject(called,0)==0:show_up()
    if not dll.get(2):desk.ended=False
    elif index>=0 and not desk.ended:
        desk.ended=True   # once: what is added to the queue later waits for the listener
        if repeat.current()==1:choose(index)
        elif index+1<len(songs) or repeat.current()==2:desk.step(1,True)
    if time.monotonic()-tag_time>(1.5 if len(unread)>60 else .3):store_tags();tag_time=time.monotonic()
    now=dll.get(0);running=dll.get(1);windows_media(now,bool(running))
    if not drag:pos.set(min(100,100*now/duration) if duration>0 else 0)
    clock.config(text=stamp(now)+'     /     '+stamp(max(0,duration)))
    go.config(text=tr('정지' if running else '재생'))
    peak=dll.get(3) if running else 0
    meter.delete('all');meter.create_rectangle(0,0,meter.winfo_width()*min(1,peak),7,fill=mint if peak<1 else '#e0566a')
    if remote:
        with server.lock:
            cmds=list(server.pending);server.pending.clear()
        for t,cmd in cmds:
            if time.monotonic()-t<4:
                remote_cmd(cmd)
        now=remote_state(dll.get(1))
        with server.lock:
            server.last=time.monotonic();server.state=now
        remote_answers()
tag_time=0
media=False;media_track=None;media_seen=(0,0.,0.)
def windows_media(now,running):
    """Media keys, headset buttons and the Windows media panel."""
    global media_track,media_seen
    if not media:return
    while k:=dll.mediaTake():
        if k==3:desk.step(1)
        elif k==4:desk.step(-1)
        elif songs and (k==1)!=bool(dll.get(1)):desk.toggle()
    at=dll.mediaJump()
    if at>=0 and index>=0:dll.seek(min(at,duration));now=dll.get(0)
    p=songs[index] if 0<=index<len(songs) else None;running=bool(dll.get(1))
    if p!=media_track:
        media_track=p;out=io.BytesIO()
        if p:picture(p,320).save(out,'JPEG',quality=88)
        row=track_row(p) if p else ['']*4
        dll.mediaShow(row[1],row[2],row[3],out.getvalue(),out.tell());media_seen=(-1,0.,0.)
    state,at,when=media_seen;wanted=0 if p is None else 1 if running else 2;t=time.monotonic()
    if state!=wanted or t-when>5 or abs(at+(t-when)*running-now)>1:
        media_seen=(wanted,now,t);dll.mediaState(wanted,now,max(0,duration))
def select_language(code):
    if code not in ('en','ko'):return
    i18n.lang=code
    def update(node):
        if isinstance(node,(tk.Button,tk.Checkbutton,tk.Label)) and node not in (title,status,ir):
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
    volume(volumeSlider.get())
    if active:pathinfo()
    if 'desk' in globals():
        desk.dismiss_outputs()
        if not desk.query:desk.placeholder(True)
        desk.request()
    save_settings()



def save_settings():
    if test or 'desk' not in globals():return
    now=session();prefs.update(now)
    new=settings.with_suffix('.new');body=json.dumps(dict(language=i18n.lang,widgets=desk.widgets,hidden=list(desk.hidden),activity=desk.activity_mode,pre=sliders[0].get(),feed=cross.get(),sort=desk.order,albums=desk.album_order,watch=watchdirs,mode=mode.current(),bands=bands,devices=profiles,flags=[v.get() for v in flags],**now))
    for wait in (.02,.08,0):   # a backup or virus scanner may hold the file for a moment. The next track saves again.
        try:new.write_text(body,encoding='utf-8');os.replace(new,settings);return
        except OSError:time.sleep(wait)
def session():
    """Where the listener is now: volume, repeat, track and window."""
    loud=volumeSlider.get()
    if volumeSlider['state']=='disabled':loud=prefs.get('volume',35)   # fixed 100% is never kept for the next start
    elif not loud:loud=desk.restore_volume
    return dict(volume=loud,repeat=repeat.current(),at=[index,str(songs[index]),round(dll.get(0),1)] if 0<=index<len(songs) else None,
        window=normal_window,zoomed=bool(user.IsZoomed(wrapper())))
def resume():
    """Continue, paused, where the last session ended."""
    try:
        loud=float(prefs.get('volume',35));again=int(prefs.get('repeat',0));at=prefs.get('at')
        if 0<loud<=100:volumeSlider.set(loud);volume(loud)
        if again in (0,1,2):repeat.current(again)
        if at:
            i,name,seconds=int(at[0]),Path(at[1]),float(at[2])
            if 0<=i<len(songs) and songs[i]==name and playable(name):
                choose(i,False)
                if index==i:dll.seek(max(0,min(seconds,duration-1)))
    except (TypeError,ValueError,IndexError):pass
def place_window():
    """The last size and position, when that place is still on a screen."""
    try:w,h,x,y=map(int,prefs['window'])
    except (KeyError,TypeError,ValueError):return
    left,top,wide,high=(user.GetSystemMetrics(i) for i in (76,77,78,79))
    w=max(960,min(w,wide));h=max(610,min(h,high))
    if not (left-40<=x<=left+wide-200 and top<=y<=top+high-120):return
    shell.geometry(f'{w}x{h}+{x}+{y}');shell.update_idletasks()
    a,b=shell.winfo_width()-w,shell.winfo_height()-h   # the frame that is taken away counts as size
    if a or b:shell.geometry(f'{w-a}x{h-b}+{x}+{y}')
def close():
    if modal is not None and modal.winfo_exists():
        modal.lift();modal.focus_force();return
    save_settings();dll.mediaClose()
    dll.shutdownAudio()
    db.close()
    if called:ct.windll.kernel32.CloseHandle(called)   # from here on a new start opens its own window
    shell.destroy()
app.protocol('WM_DELETE_WINDOW',app.withdraw)
shell.protocol('WM_DELETE_WINDOW',close)
scan();layout();profile();select_list('@queue')
for i,b in enumerate(bands):
    dll.bandConfig(i,*b)
    if i<5:sliders[i+1].set(b[1]);labels[i+1].config(text=f'{b[0]:g} Hz')
WHT=fg;GREY=sub;CORAL=mint;INK=bg;SIDE='#19191f'
@lru_cache(160)
def font(size,bold,korean,symbol):
    name='segmdl2' if symbol else ('malgunbd' if bold else 'malgun') if korean else 'seguisb' if bold else 'segoeui'
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/(name+'.ttf')),size)
@lru_cache(20000)
def drawable(ch,bold):
    """Whether Malgun Gothic has this character. Without it a box would be drawn."""
    f=font(20,bold,True,False);a,b=f.getmask(ch),f.getmask('\U0010ffff')
    return ch.isspace() or a.size!=b.size or bytes(a)!=bytes(b)
dll.words.argtypes=[P,P,P,I,I,I,ct.c_uint,ct.c_void_p,I,I]
@lru_cache(600)
def words(s,size,bold,limit,col):
    """Text with characters that Malgun Gothic lacks, drawn by Windows: picture and width."""
    kinds={unicodedata.name(c,'').split()[0] if unicodedata.name(c,'') else '' for c in s}
    family,locale=('Yu Gothic UI','ja-JP') if kinds&{'HIRAGANA','KATAKANA'} else ('Malgun Gothic','ko-KR') if 'HANGUL' in kinds else ('Microsoft YaHei UI','zh-CN') if 'CJK' in kinds else ('Segoe UI','en-US')
    r,g,b=ImageColor.getrgb(col);high=size*2
    look=(s,family,locale,size,(600 if family=='Segoe UI' else 700) if bold else 400,round(limit),r<<16|g<<8|b)
    wide=dll.words(*look,None,0,high)
    if not wide:return None,0
    raw=ct.create_string_buffer((wide+2)*high*4)
    if not dll.words(*look,raw,wide+2,high):return None,0
    return Image.frombytes('RGBA',(wide+2,high),raw.raw,'raw','BGRa'),wide
@lru_cache(10)
def asset(file):
    with Image.open(assets/file) as a:return a.copy()
def embedded(f,limit):
    """Windows' picture for a file: the cover inside a track, or the image itself."""
    if not f.is_file():return None
    raw=ct.create_string_buffer(limit*limit*3);side=dll.artwork(str(f),raw,limit)
    return Image.frombytes('RGB',(side,side),raw.raw[:side*side*3]) if side else None
def picture(p,n):
    if n<=160:return thumb(p,n)
    for f in (p.parent/'cover.jpg',p.parent/'folder.jpg',p.parent/'cover.png',p):
        im=embedded(f,n)
        if im:return im.resize((n,n),Image.Resampling.LANCZOS)
    return thumb(p,n)
@lru_cache(150)
def thumb(p,n):
    for f in (p.parent/'cover.jpg',p.parent/'folder.jpg',p.parent/'cover.png',p):
        im=embedded(f,256)
        if im:return im.resize((n,n),Image.Resampling.LANCZOS)
    im=asset('sleeve.png').crop((105,90,695,680)).resize((n,n))
    return ImageOps.colorize(im.convert('L'),'#151326',['#ff9361','#a998f0','#6cc6ba','#fa8c9b','#8cb9f5'][sum(p.parent.name.encode())%5])
def wrapper():
    return frame_of(shell)
normal_window=prefs.get('window')
def trim_frame(event=None):
    global normal_window
    if event is None or event.widget is shell:
        drop_caption(wrapper())
        if shell.state()=='normal' and shell.winfo_viewable() and not shell.attributes('-fullscreen'):
            normal_window=[shell.winfo_width(),shell.winfo_height(),shell.winfo_x(),shell.winfo_y()]
def show_up():
    """LUMA was started once more: bring its window to the front."""
    if user.IsIconic(wrapper()):user.ShowWindow(wrapper(),9)
    w=modal if modal is not None and modal.winfo_exists() else shell
    w.lift();w.focus_force()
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
        self.module='파라메트릭 EQ';self.link='wifi';self.band_id=2;self.curve_ch=0;self.points=[];self.routing=None;self.route_id=0
        self.history=[];self.rowhits=[];self.listhits=[];self.order=prefs.get('sort','추가 순')
        self.restore_volume=35;self.notice='';self.notice_timer=None;self.db_version=-1
        self.page='홈';self.scroll=0;self.query='';self.group=None
        self.targets=[];self.foot=[];self.hot=None;self.dragging=None;self.job=None
        self.c=tk.Canvas(shell,bg=INK,highlightthickness=0)
        self.c.pack(expand=True,fill='both')
        self.moving=None;self.spent=False;self.grab=None;self.lift=None;self.earlier=None;self.ended=False;self.tilehits=[];self.tile_step=270
        self.album_order=prefs.get('albums','추가 순');self.listed=None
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
        for letter,fn in (('o',lambda:self.importer(False)),('Shift-o',lambda:self.importer(True)),('q',lambda:self.nav('대기열')),('s',save_list),('m',self.mute),('f',self.focus_search)):
            for key in (letter,letter[:-1]+letter[-1].upper()):shell.bind(f'<Control-{key}>',lambda e,fn=fn:fn())   # Caps Lock swaps the case
        self.placeholder(True)
        shell.bind('<space>',lambda e:None if e.widget==self.box else self.toggle())
        shell.bind('<Control-Right>',lambda e:self.step(1));shell.bind('<Control-Left>',lambda e:self.step(-1))
        shell.bind('<Control-Up>',lambda e:self.nudge(5));shell.bind('<Control-Down>',lambda e:self.nudge(-5))
        for key,fn in (('Left',lambda:self.skip(-10)),('Right',lambda:self.skip(10)),('Up',lambda:self.move_page(-1)),('Down',lambda:self.move_page(1)),
                       ('Prior',lambda:self.move_page(-1,True)),('Next',lambda:self.move_page(1,True)),('Home',lambda:self.move_page(-10**6)),('End',lambda:self.move_page(10**6))):
            shell.bind(f'<{key}>',lambda e,fn=fn:fn() if self.output_popup is None and e.widget!=self.box else None)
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
    def nudge(self,d):
        if actual_bits or volumeSlider['state']=='disabled':self.notify('고정 출력에서는 재생을 일시 정지하세요');return
        v=max(0,min(100,round(volumeSlider.get())+d));volumeSlider.set(v);volume(v);self.footer()
    def skip(self,seconds):
        if index>=0 and duration>0:dll.seek(max(0,min(duration,dll.get(0)+seconds)));self.footer()
    def line(self):return self.tile_step if self.page=='앨범' and not self.group else 64
    def move_page(self,rows,page=False):
        if page:rows*=max(1,(self.bar-232)//self.line())
        self.scroll=max(0,min(self.scrollmax,self.scroll+rows*self.line()));self.request()
    def wheel(self,e):
        if self.bar is not None and e.y>=self.bar and e.x>=self.w-300 and e.widget is self.c:
            if not actual_bits and volumeSlider['state']!='disabled':self.nudge(round(e.delta/60))
            return
        if self.page=='사운드' and self.module=='파라메트릭 EQ' and self.hit(e.x,e.y)=='graph':
            self.eq_change(q=round(max(.05,min(100,bands[self.band_id][2]*1.1**(e.delta/120))),3));return
        self.scroll=max(0,min(self.scrollmax,self.scroll-int(e.delta/120)*(self.line() if self.line()>64 else 128)));self.request()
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
        elif not self.spent:self.click(e)   # the second half of a double click must not undo the first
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
                if 218<=x<284 and 12<=y and index>=0:text='이 곡의 앨범'
            elif abs(x-self.w+218)<18:text='음소거 전환  Ctrl+M'
            elif self.w-193<=x<self.w-60:text='볼륨  휠 · Ctrl+↑↓'
            elif 218<=x<284 and index>=0:text='이 곡의 앨범'
            elif duration>0 and self.seekbox[0]<=x<=sum(self.seekbox) and 58<=y<86:text=stamp((x-self.seekbox[0])/self.seekbox[1]*duration)
            elif abs(x-self.w+266)<18:text='동기화 가사'
        elif y<0 and self.width+self.x-50<=x<self.width+self.x and any(yy<=e.y<yy+58 for yy,p,i in self.rowhits):text='곡 메뉴  ·  우클릭'
        elif y<0 and self.width+self.x-50<=x<self.width+self.x and any(yy<=e.y<yy+52 for yy,name in self.listhits):text='목록 메뉴  ·  우클릭'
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
        self.tip_job=shell.after(1 if text[:1].isdigit() else 420,show) if text else None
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
        self.hide_hint();self.c.focus_set();fn=self.hit(e.x,e.y);self.spent=False;self.grab=None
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
        elif fn and self.page in ('대기열','목록 보기') and self.x<=e.x<self.x+self.width-94 and (row:=next((r for r in self.rowhits if r[0]<=e.y<r[0]+58),None)):
            self.grab=(*row,e.y,fn)   # plays when released, moves the track when dragged
        elif fn:self.run(fn,e)
    def place(self):
        return self.page,self.group and self.group[0],index,dll.get(1),self.output_popup is None
    def run(self,fn,e):
        was=self.place();fn();self.request()
        self.spent=80<=e.y<self.bar and e.x>=self.side and self.place()!=was
    def drag_row(self,e):
        """Carry a track of the queue or a playlist to another place."""
        yy,p,i,y0,fn=self.grab
        if self.lift is None:
            if abs(e.y-y0)<7:return
            self.hide_hint();self.c.configure(cursor='sb_v_double_arrow')
            row=self.background.crop((self.x+1,yy+1,self.x+self.width-1,yy+57));card=Image.new('RGBA',(self.width,58),EDGE)
            card.paste(ImageChops.lighter(row,Image.new('RGB',row.size,CARD)),(1,1),rounded_mask(*row.size,10));card.putalpha(rounded_mask(self.width,58,11))
            self.carried=ImageTk.PhotoImage(card)
            self.lift_job=shell.after(1,self.drift)
        self.lift=(e.y,e.y-y0);self.show_lift()
    def landing(self):
        first,_,i=self.rowhits[0];size=len(songs) if self.page=='대기열' else len(self.listed[2])
        return max(0,min(size,i+round((self.lift[0]-first)/64)))
    def show_lift(self):
        self.c.delete('lift')
        if self.lift is None or not self.rowhits:return
        first,_,i=self.rowhits[0];y=max(first-4,min(self.bar-3,first+(self.landing()-i)*64-3))
        self.c.create_image(self.x+8,self.lift[0]-29,image=self.carried,anchor='nw',tags='lift')
        self.c.create_rectangle(self.x,y,self.x+self.width,y+3,fill=CORAL,outline='',tags='lift')
    def drift(self):
        """Scroll while a track is held near the upper or lower edge."""
        if self.lift is None:return
        d=-64 if self.lift[0]<190 else 64 if self.lift[0]>self.bar-36 else 0
        if d and 0<=self.scroll+d<=self.scrollmax+63:
            self.scroll=max(0,min(self.scrollmax,self.scroll+d));self.render();self.show_lift()
        self.lift_job=shell.after(110,self.drift)
    def motion(self,e):
        if self.grab:self.drag_row(e);return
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
        if self.grab:
            yy,p,i,y0,fn=self.grab;self.grab=None
            if self.lift is None:self.run(fn,e);return
            j=self.landing() if self.rowhits else i;self.lift=None;shell.after_cancel(self.lift_job);self.c.delete('lift');self.c.configure(cursor='')
            j-=j>i
            if j!=i:self.reorder(p,i,j)
            return
        if self.dragging=='seek' and duration>0:dll.seek(self.preview*duration)
        self.dragging=None
    def notify(self,msg):
        self.notice_key=msg;self.notice=tr(msg)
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
    def popup(self,items,px,py,title='',raw=0,name=''):
        """Menu at a place on the screen. title is a text of LUMA, name is one of the listener and stays as it is."""
        self.dismiss_outputs();self.hide_hint()
        self.menu_items=[(str(label) if raw else tr(str(label)),fn) for label,fn in items if label]
        if not self.menu_items:return
        self.menu_title=name or tr(title)
        menu_icons={tr(key):icon for key,icon in [('지금 재생',0xe768),('다음에 재생',0xe893),('대기열 끝에 추가',0xe710),('즐겨찾기에 추가',0xeb51),('즐겨찾기 해제',0xeb52),('파일 경로 복사',0xe8c8),('위로 이동',0xe74a),('아래로 이동',0xe74b),('대기열에서 빼기',0xe738),('이름 바꾸기',0xe8ac),('재생목록 삭제',0xe74d),('음악 파일 선택',0xe8d6),('폴더 추가',0xe710),('폴더 자동 수집',0xe72c),('자동 수집 폴더',0xed25),('일시 정지',0xe769),('전체 재생',0xe768),('재생목록에 추가',0xe142),('새 재생목록',0xe710),('재생목록에서 빼기',0xe738),('라이브러리에서 빼기',0xe738),('이 곡의 앨범',0xe93c),('이 아티스트의 곡',0xe77b),('목록 저장',0xe74e),('이전 대기열로 되돌리기',0xe7a7),('대기열 비우기',0xe74d)]}
        is_filter=title=='필터'
        self.menu_active=next((i for i,(label,fn) in enumerate(self.menu_items) if label.strip().startswith('✓')),0)
        self.menu_count=min(len(self.menu_items),max(3,min(10,(self.h-142)//42)))
        self.menu_top=max(0,min(len(self.menu_items)-self.menu_count,self.menu_active-2))
        width=min(450,max(244,round(max(font(14,True,True,False).getlength(label) for label,_ in self.menu_items))+92))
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
                self.d.line((15,41,width-15,41),fill=EDGE)
            for j in range(self.menu_count):
                i=j+self.menu_top;label=self.menu_items[i][0]
                y=9+(39 if self.menu_title else 0)+j*42
                selected=label.strip().startswith('✓')
                if i==self.menu_active:self.rect(8,y,width-16,40,'#473136' if selected else '#373742',9)
                name,_,keys=label.strip().lstrip('✓').strip().partition('      ')
                indent=22
                if is_filter:
                    coords=[[(0,0),(5,0),(9,-6),(12,-8),(16,-6),(20,0),(26,0)],[(0,-6),(8,-6),(17,3),(26,3)],[(0,3),(8,3),(17,-6),(26,-6)],[(0,-4),(14,-4),(18,-2),(26,8)],[(0,8),(8,-2),(12,-4),(26,-4)],[(0,-3),(8,-3),(13,8),(18,-3),(26,-3)]]
                    self.d.line([(22+a,y+20+b) for a,b in coords[i]],fill=CORAL if selected else GREY,width=2)
                    indent=62
                else:
                    if name in menu_icons or raw:
                        self.ico(30,y+20,menu_icons.get(name,raw),16,CORAL if i==self.menu_active else GREY)
                        indent=54
                self.txt(indent,y+19,name,14,CORAL if selected else WHT,selected,width-indent-34,raw=True)
                if keys:self.txt(width-20-round(font(12,False,False,False).getlength(keys.strip())),y+20,keys.strip(),12,GREY,raw=True)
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
        albums=self.page=='앨범';now=self.album_order if albums else self.order
        def change(name):
            if albums:self.album_order=name
            else:self.order=name
            self.scroll=0;self.request()
        self.popup([(('✓   ' if n==now else '     ')+n,lambda n=n:change(n)) for n in (('추가 순','앨범','아티스트') if albums else ('추가 순','곡 제목','아티스트','앨범'))],shell.winfo_rootx()+self.x+self.width-(101 if albums else 256),shell.winfo_rooty()+120)
    def right(self,e):
        if self.output_popup is not None:self.dismiss_outputs();return
        for yy,p,i in self.rowhits:
            if self.x<=e.x<self.x+self.width and yy<=e.y<yy+58:
                self.track_menu(p,i);return
        for yy,name in self.listhits:
            if self.x<=e.x<self.x+self.width and yy<=e.y<yy+52:
                self.list_menu(name);return
        for left,top,right,bottom,name,ps in self.tilehits:
            if left<=e.x<right and top<=e.y<bottom:
                self.track_menu(ps,-1) if isinstance(ps,Path) else self.group_menu(name,ps,True)
                return
    def group_menu(self,name,ps,play=False):
        """Menu for a whole album, artist or playlist."""
        self.popup([('전체 재생' if play else '',lambda:self.start(ps[0],ps))]+self.group_items(ps),*shell.winfo_pointerxy(),name=name)
    def group_items(self,ps):
        return [('다음에 재생',lambda:self.enqueue(ps,True)),('대기열 끝에 추가',lambda:self.enqueue(ps,False)),('재생목록에 추가',lambda:self.add_to_list(ps))]
    def queue_menu(self):
        self.popup([('목록 저장      Ctrl+S' if songs else '',save_list),('이전 대기열로 되돌리기' if self.earlier else '',self.undo_queue),('대기열 비우기' if len(songs)>(index>=0) else '',self.clear_queue)],shell.winfo_rootx()+self.x+self.width-260,shell.winfo_rooty()+120)
    def keep(self):
        """Remember the queue before it is replaced, so that it can come back."""
        if songs:self.earlier=(songs[:],index,dll.get(0) if index>=0 else 0,bool(dll.get(1)))
    def undo_queue(self):
        global index
        follow()
        old,i,at,played=self.earlier;p=songs[index] if 0<=index<len(songs) else None
        self.earlier=None;self.keep()
        if p is not None and 0<=i<len(old) and old[i]==p:songs[:]=old;index=i   # the same track plays on
        else:
            dll.set(7,0);dll.unqueue();songs[:]=old;index=-1
            if 0<=i<len(old) and playable(old[i]):
                choose(i,False)
                if index==i:
                    dll.seek(at)
                    if played:play()
        self.changed();self.notify('이전 대기열로 되돌렸습니다')
    def clear_queue(self):
        global index
        follow()
        self.keep();songs[:]=[songs[index]] if 0<=index<len(songs) else []
        index=0 if songs else -1
        self.scroll=0;self.changed();self.notify('현재 곡만 남기고 비웠습니다' if songs else '대기열을 비웠습니다')
    def list_paths(self,name):
        """Tracks of a saved playlist as they are now."""
        if self.listed is None or self.listed[:2]!=(name,db.total_changes):
            found=db.execute('SELECT items FROM lists WHERE name=?',(name,)).fetchone()
            self.listed=(name,db.total_changes,list(map(Path,json.loads(found[0]))) if found else [])
        return self.listed[2][:]
    def add_to_list(self,ps):
        def put(name):
            old=self.list_paths(name);known=set(old);new=[p for p in dict.fromkeys(ps) if p not in known]
            if new:persist(name,old+new);lists()
            self.notify(f'재생목록에 {len(new)}곡을 추가했습니다' if new else '이미 재생목록에 있습니다')
        def parse(value):
            name=list_name(value)
            if db.execute('SELECT 1 FROM lists WHERE name=?',(name,)).fetchone():raise Refused('같은 이름의 재생목록이 이미 있습니다')
            return name
        names=[n for n, in db.execute("SELECT name FROM lists WHERE name!='@queue' ORDER BY name")]
        self.popup([(tr('새 재생목록'),lambda:prompt(tr('새 재생목록'),tr('목록 이름'),'',parse,put,'저장'))]+[(n,lambda n=n:put(n)) for n in names],*shell.winfo_pointerxy(),'재생목록에 추가',raw=0xe142)
    def reorder(self,p,i,j):
        """Move a track from place i to place j, in the queue or in the open playlist."""
        global index
        follow()
        items=songs if self.page=='대기열' else self.list_paths(self.group[0])
        if not (0<=i<len(items) and 0<=j<len(items)) or items[i]!=p:return
        items.insert(j,items.pop(i))
        if items is not songs:persist(self.group[0],items);self.request();return
        if index==i:index=j
        elif i<index<=j:index-=1
        elif j<=index<i:index+=1
        self.changed()
    def drop_from_list(self,p,i):
        items=self.list_paths(self.group[0])
        if i<len(items) and items[i]==p:
            items.pop(i);persist(self.group[0],items);self.notify('재생목록에서 뺐습니다')
    def open_album(self,p):
        key=album_of(p);ps=[q for q in reversed(self.database) if album_of(q)==key]
        if ps:self.nav('앨범',(key[0],ps))
        else:self.notify('라이브러리에 없는 곡입니다')
    def open_artist(self,p):
        name=tags(p)[1];ps=[q for q in self.database if tags(q)[1]==name]
        if ps:self.nav('아티스트',(name,ps))
        else:self.notify('라이브러리에 없는 곡입니다')
    def forget(self,ps):
        """Take tracks out of the library. The music files are never touched."""
        db.executemany('DELETE FROM tracks WHERE path=?',[(str(p),) for p in ps]);db.commit()
        favorites.difference_update(ps);self.notify(f'라이브러리에서 {len(ps)}곡을 뺐습니다')
    def tidy(self):
        here=lru_cache(None)(lambda drive:Path(drive).exists())   # an unplugged drive does not make its music missing
        gone=[p for p in self.database if here(p.anchor) and not p.is_file()]
        if not gone:self.notify('사라진 파일이 없습니다')
        elif confirm('사라진 파일 정리',tr('파일을 찾을 수 없는 {}곡을 라이브러리에서 뺄까요?\n이 곡들의 즐겨찾기와 재생 횟수도 지워집니다.').replace('{}',f'{len(gone):,}'),True):self.forget(gone)
    def watched(self):
        def stop(folder):
            if confirm('자동 수집 중지',tr('“{}” 폴더에서 새 곡을 더 이상 찾지 않을까요?\n이미 추가한 곡은 그대로 남습니다.').replace('{}',folder)) and folder in watchdirs:
                watchdirs.remove(folder);save_settings();self.notify('자동 수집을 멈췄습니다')
        self.popup([(f,lambda f=f:stop(f)) for f in watchdirs],shell.winfo_rootx()+self.w-256,shell.winfo_rooty()+62,'자동 수집 폴더',raw=0xed25)
    def track_menu(self,p,i):
        now='일시 정지' if 0<=index<len(songs) and songs[index]==p and dll.get(1) and (self.page!='대기열' or i==index) else '지금 재생'
        if self.page=='대기열':
            if i>=len(songs) or songs[i]!=p:return
            items=[(now,lambda:self.play_at(i))]
            if i>0:items.append(('위로 이동',lambda:self.edit(i,-1)))
            if i+1<len(songs):items.append(('아래로 이동',lambda:self.edit(i,1)))
            if i!=index:items.append(('대기열에서 빼기',lambda:self.edit(i,0)))
            items.append(('재생목록에 추가',lambda:self.add_to_list([p])))
        elif not p.is_file():items=[('라이브러리에서 빼기' if p in self.database else '',lambda:self.forget([p]))]
        else:items=[(now,lambda:self.play_one(p))]+self.group_items([p])
        if self.page=='목록 보기':items.append(('재생목록에서 빼기',lambda:self.drop_from_list(p,i)))
        if self.page!='앨범':items.append(('이 곡의 앨범',lambda:self.open_album(p)))
        if self.page!='아티스트' and tags(p)[1]:items.append(('이 아티스트의 곡',lambda:self.open_artist(p)))
        items.extend([('즐겨찾기 해제' if p in favorites else '즐겨찾기에 추가',lambda:self.like(p)),('파일 경로 복사',lambda:self.copy_path(p))])
        self.popup(items,*shell.winfo_pointerxy(),name=p.stem)
    def copy_path(self,p):
        shell.clipboard_clear();shell.clipboard_append(str(p));self.notify('클립보드에 복사했습니다')
    def changed(self):
        persist();refresh();queue();self.request()
    def enqueue(self,p,soon):
        """Add one track, or a list of them, to the queue."""
        ps=[q for q in (p if isinstance(p,list) else [p]) if q.is_file()]
        if not ps:self.notify('파일을 찾을 수 없습니다');return
        follow();at=ahead() if soon else len(songs);songs[at:at]=ps
        self.changed();self.notify(f'{len(ps)}곡을 대기열에 추가했습니다' if len(ps)>1 else '다음 곡으로 추가했습니다' if soon else '대기열 끝에 추가했습니다')
    def play_at(self,i):
        follow()
        if i==index:self.toggle();return
        if not songs[i].is_file():self.notify('파일을 찾을 수 없습니다');return
        if not choose(i):self.explain()
    def explain(self):
        """Say why the track chosen last does not play."""
        if trouble:self.notify(trouble)
    def play_one(self,p):
        if not p.is_file():self.notify('파일을 찾을 수 없습니다');return
        follow()
        if index>=0 and songs[index]==p:self.toggle();return
        new=p not in songs;i=index+1 if new else songs.index(p)
        if new:songs.insert(i,p)
        if not choose(i):
            if new and songs[i:i+1]==[p]:songs.pop(i)
            self.explain()
        if new:self.changed()
    def edit(self,i,direction):
        global index
        follow();j=i+direction
        if not 0<=i<len(songs) or not 0<=j<len(songs):return
        if direction:
            songs[i],songs[j]=songs[j],songs[i]
            if index==j:index=i
            elif index==i:index=j
        elif i!=index:
            self.keep();songs.pop(i)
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
    def step(self,n,auto=False,at=None):
        """Next or previous track. Tracks that cannot be played are passed over."""
        if not songs:return
        follow();before=spot();i=index if at is None else at;passed=0
        for _ in range(min(len(songs),300)):
            i+=n
            if repeat.current()==2:i%=len(songs)
            if not 0<=i<len(songs):break
            if direct.get() and not auto:
                if not choose(i):self.explain()
                return
            if playable(songs[i]):
                if choose(i,True,False):
                    if passed:self.notify(f'재생할 수 없는 {passed}곡을 건너뛰었습니다')
                    return
                if not active:
                    self.explain();go_back(*before);return
            passed+=1
        go_back(*before)
        if passed:self.notify('재생할 수 있는 곡이 없습니다')
        elif n<0 and index==0:dll.seek(0)
        elif not auto:self.notify('대기열의 마지막 곡입니다')

    def toggle(self):
        if index<0 and not songs and self.database:self.start(self.database[0],self.database)
        elif not songs:self.importer(False)
        else:go.invoke()
    def import_menu(self):
        self.popup([('음악 파일 선택      Ctrl+O',lambda:self.importer(False)),('폴더 추가      Ctrl+Shift+O',lambda:self.importer(True)),('폴더 자동 수집',self.autowatch),('자동 수집 폴더' if watchdirs else '',self.watched)],shell.winfo_rootx()+self.w-256,shell.winfo_rooty()+62)
    def importer(self,folder):
        if add(folder):self.nav('홈')
    def start(self,p,paths):
        global index
        if p not in paths:return
        if paths!=songs:
            self.keep();dll.set(7,0);dll.unqueue();songs[:]=paths;persist();index=-1
        self.step(1,at=songs.index(p)-1)
    def credits(self):
        reader(tr('라이선스'),Path(__file__).with_name('Credits.txt').read_text(encoding='utf-8'),84,26)
    def config(self):
        app.deiconify();app.update_idletasks();dwm(frame_of(app),20,1);dwm(frame_of(app),35,0x161111)
        refresh();app.lift();app.focus_force()
    @steady(160)
    def poll(self):
        state=(index,dll.get(1),title['text'],len(songs),len(favorites),db.total_changes,bypass,wet,loadedIR,active,actual_bits,device.get(),status['text'],repeat.get(),tuple(remote),self.page=='사운드' and self.module=='원격 제어' and (TAILSCALE/'tailscale.exe').is_file())
        if state!=self.last:
            before,self.last=self.last,state
            if before is None or before[0]!=index or before[2]!=title['text']:
                p=songs[index] if 0<=index<len(songs) else None;row=track_row(p) if p else None
                shell.title(f'{row[1]} · {row[2]} · LUMA' if p else 'LUMA');save_settings()
            self.request()
        f=(int(dll.get(0)*5),dll.get(1),volumeSlider.get(),index,repeat.get(),len(favorites))
        if self.lastfoot!=f and self.bar is not None and not self.dragging:
            self.lastfoot=f;self.footer()
        if hasattr(self.output_popup,'signal_state'):self.paint_signal(self.output_popup)
    def begin(self,w,h,color):
        self.im=Image.new('RGB',(w,h),color);self.d=ImageDraw.Draw(self.im)
    def txt(self,x,y,s,size=14,col=WHT,b=False,limit=0,center=False,sym=False,raw=False):
        s=unicodedata.normalize('NFC',str(s) if raw else tr(str(s))).replace('\n',' ').replace('\t',' ')   # files from a Mac have letters in parts
        wide=not sym and any(ord(c)>255 for c in s)
        if wide and not all(drawable(c,b) for c in s):
            drawn,w=words(s,size,b,max(0,limit),col)
            if drawn:
                x=round(x-w/2 if center else x);self.im.paste(drawn,(x,round(y)-size),drawn);return x+w
        f=font(size,b,wide,sym)
        if limit and f.getlength(s)>limit:
            n=0;m=len(s)
            while n<m:
                k=(n+m+1)//2
                if f.getlength(s[:k]+'…')>limit:m=k-1
                else:n=k
            s=s[:n]+'…'
        self.d.text((x,y),s,font=f,fill=col,anchor='mm' if center else 'lm')
        return x+f.getlength(s)
    def ico(self,x,y,code,sz=18,col=WHT):
        self.txt(x,y,chr(code),sz,col,center=True,sym=True)
    def rect(self,x,y,w,h,c,r=10):
        if r and w>0 and h>0 and (w<=480 and h<=90 or min(w,h)>2*r) and all(isinstance(v,int) for v in (x,y,w,h)):
            if w<=480 and h<=90:self.im.paste(c,(x,y,x+w,y+h),rounded_mask(w,h,r));return
            # Large cards: plain fill plus smooth corners, so they match the small ones.
            m=rounded_mask(2*r,2*r,r)
            self.d.rectangle((x+r,y,x+w-r-1,y+h-1),fill=c);self.d.rectangle((x,y+r,x+w-1,y+h-r-1),fill=c)
            for a,b,i,j in ((x,y,0,0),(x+w-r,y,r,0),(x,y+h-r,0,r),(x+w-r,y+h-r,r,r)):
                self.im.paste(c,(a,b,a+r,b+r),m.crop((i,j,i+r,j+r)))
        else:self.d.rounded_rectangle((x,y,x+w-1,y+h-1),r,fill=c)
    def dot(self,x,y,r,c):
        self.rect(int(x)-r,int(y)-r,2*r,2*r,c,r)
    def card(self,x,y,w,h):
        self.rect(x,y,w,h,CARD,12)
    def switch(self,x,y,on):
        self.rect(x,y-12,46,24,CORAL if on else '#484852',12);self.dot(x+(34 if on else 12),y,9,WHT)
    def heading(self,x,y,name,right,note='',raw=False):
        """Page title and a short fact beside it. right is where the page buttons begin."""
        end=int(self.txt(x,y+20,name,28,WHT,True,right-x-16,raw=raw))+18
        if note and right-end>60:self.txt(end,y+24,note,13,GREY,True,right-end-14)
    def section(self,x,y,name):
        self.txt(x,y,name,18,WHT,True)
    def empty(self,x,y,msg,fn=None):
        self.txt(x,y+96,msg,15,GREY)
        if fn:self.pill(x,y+124,132,'음악 추가',fn,True,0xe710)
    def scrollmark(self,x,top,bottom):
        if self.scrollmax:self.rect(x+14,top+int(max(0,bottom-top-54)*min(1,self.scroll/self.scrollmax)),3,48,BAR,1)
    def menu_surface(self,x,y,w,h):
        self.im=self.background.crop((x,y,x+w,y+h))
        self.d=ImageDraw.Draw(self.im)
        self.im.paste('#50505c',(0,0,w,h),rounded_mask(w,h,16))
        self.im.paste(CARD,(1,1,w-1,h-1),rounded_mask(w-2,h-2,15))
    def pic(self,img,x,y,w,h,r=8):
        self.im.paste(ImageOps.fit(img,(w,h),method=Image.Resampling.LANCZOS),(x,y),rounded_mask(w,h,r))
    def action(self,x,y,w,h,fn):
        self.areas.append((x,y+self.off,x+w,y+h+self.off,fn))
    def pill(self,x,y,w,label,fn,light=False,icon=None,more=False,idle=False):
        self.rect(x,y,w,38,PALE if light else PILL,19)
        col=DEEP if light else '#77757f' if idle else WHT
        if icon:self.ico(x+22,y+19,0xe710 if icon==0xe838 else icon,14,col)
        if more:self.ico(x+w-20,y+20,0xe70d,10,col)
        self.txt(x+w//2+(9 if icon else -8 if more else 0),y+18,label,14,col,True,center=True)
        self.action(x,y,w,38,fn)
    def render(self):
        self.job=None;self.hot=None;self.c.delete('hover');self.hide_hint()
        self.w=max(960,self.c.winfo_width());self.h=max(610,self.c.winfo_height())
        w=self.w;h=self.h-96;self.bar=h
        self.rowhits=[];self.listhits=[];self.tilehits=[];self.targets=[];self.areas=self.targets;self.off=0
        self.begin(w,h,INK)
        side=202 if w>1100 else 176
        self.side=side
        self.rect(0,0,side,h,SIDE,0)
        self.im.paste(asset('mark.png').resize((32,32)),(24,27),asset('mark.png').resize((32,32)).getchannel('A'))
        self.txt(66,42,'LUMA',23,WHT,True);self.action(20,20,130,50,self.credits)
        for section,yy in [('라이브러리',96),('도구',370)]:self.txt(26,yy,section,12,'#93919f',True)
        for i,(label,code,fn) in enumerate([('홈',0xe80f,None),('아티스트',0xe77b,None),('앨범',0xe93c,None),('모든 곡',0xe8d6,None),('즐겨찾기',0xeb52,None),('최근 재생',0xe81c,None),('사운드',0xe9e9,None),('재생목록',0xe142,None),('설정',0xe713,None)]):
            y=114+i*38+(46 if i>=6 else 0)
            sel=self.page==label
            if sel:self.rect(13,y,side-26,36,PICKED,10)
            self.ico(36,y+20,code,17,CORAL if sel else '#b9b6c2')
            self.txt(57,y+19,label,15,CORAL if sel else '#e0dfe6',sel)
            self.action(13,y,side-26,37,fn or (lambda name=label:self.nav(name)))
        if h>=558:
            sel=self.page=='대기열'
            self.rect(13,507,side-26,36,PICKED if sel else CARD,10)
            self.ico(36,527,0xe142,17,CORAL)
            self.txt(57,526,'대기열',15,CORAL if sel else WHT,True)
            self.txt(side-40,526,str(len(songs)),13,CORAL,True,center=True)
            self.action(13,505,side-26,39,lambda:self.nav('대기열'))
        if h>=640:
            self.d.line((22,h-83,side-22,h-83),fill=LINE)
            self.ico(34,h-45,0xe767,17,CORAL)
            self.txt(53,h-56,'오디오 출력',12,GREY)
            self.txt(53,h-34,source if active else '장치 선택',13,WHT,True,side-81)
            self.ico(side-24,h-55,0xe70d,10,GREY)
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
            self.dot(w-439,43,4,'#69dabb' if active else CORAL)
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
            listed=self.page=='목록 보기'
            if listed:paths=self.list_paths(self.group[0])
            elif self.group:paths=self.group[1]
            elif self.page=='검색':paths=self.results()
            elif self.page=='최근 재생':paths=self.recent()
            elif self.page=='즐겨찾기':paths=[p for p in paths if p in favorites]
            elif self.page=='대기열':paths=songs[:]
            sortable=self.page in ('검색','모든 곡','즐겨찾기')
            if sortable:paths=self.ordered(paths)
            waiting=self.page=='대기열'
            right=x+width-(121*(listed or waiting) if not paths else 276 if sortable or self.group else 280 if waiting else 143)
            self.heading(x,y,self.group[0] if self.group else self.page,right,f'{len(paths):,}곡',raw=bool(self.group))
            if listed:self.pill(x+width-(276 if paths else 121),y+1,121,'목록 관리',lambda:self.list_menu(self.group[0]),more=True)
            elif self.group and paths:self.pill(x+width-276,y+1,121,'더 보기',lambda:self.group_menu(self.group[0],self.group[1]),more=True)
            if waiting and (paths or self.earlier):self.pill(x+width-(280 if paths else 125),y+1,125,'대기열 관리',self.queue_menu,more=True)
            if paths:
                if sortable:self.pill(x+width-276,y+1,121,self.order,self.order_menu,more=True)
                if waiting:self.pill(x+width-143,y+1,143,'현재 곡 찾기',self.locate,True)
                else:self.pill(x+width-143,y+1,143,'전체 재생',lambda:self.start(paths[0],paths),True,0xe768)
                self.txt(x+69,y+56,'제목 / 아티스트',12,GREY,True)
                self.txt(x+width//2,y+56,'앨범',12,GREY,True)
                self.txt(x+width-165,y+56,'포맷',12,GREY,True)
                self.d.line((x,y+74,x+width,y+74),fill=LINE)
            self.rows(paths,x,y+82,width,h)
        if self.notice:
            tw=min(width-20,round(font(14,True,True,False).getlength(self.notice))+54)
            mid=x+width//2
            self.rect(mid-tw//2,h-58,tw,38,PALE,19)
            self.txt(mid,h-40,self.notice,14,DEEP,True,tw-24,True)
        self.background=self.im
        self.mainpic=ImageTk.PhotoImage(self.im);self.c.delete('base')
        self.c.create_image(0,0,image=self.mainpic,anchor='nw',tags='base')
        self.footer()
        if self.lift is not None:self.show_lift()
    def recent(self):
        return [Path(p) for p, in db.execute('SELECT path FROM tracks WHERE last>0 ORDER BY last DESC LIMIT 300')]
    def show_remote(self):
        self.module='원격 제어';self.nav('사운드');shell.deiconify();shell.lift();shell.focus_force()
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
        save_settings();self.request()
    @staticmethod
    @lru_cache(24)
    def shortcut_art(i,w,clear):
        """Card picture that fades into its own background behind the label."""
        a=ImageOps.fit(asset(f'{i}.png').convert('RGB'),(w,92),method=Image.Resampling.LANCZOS)
        fade=Image.new('L',(w,1));fade.putdata([round(255*max(0,min(1,(clear+56-j)/56))) for j in range(w)])
        a.paste(asset(f'{i}.png').convert('RGB').getpixel((2,2)),(0,0),fade.resize((w,92)))
        return a
    def page_activity(self,d):
        self.tile_start=max(0,self.tile_start+d);self.request()
    def activity(self,mode):
        self.activity_mode=mode;self.tile_start=0;save_settings();self.request()
    def grouped(self):
        """Albums and artists of the library, worked out again only when it changed."""
        if not self.collections or self.collections[0]!=self.db_version:
            groups={};artists={}
            for p in self.database:
                t,ar,al,genre,yr=tags(p)
                groups.setdefault((al or p.parent.name,p.parent),[]).append(p)
                if ar:artists.setdefault(ar,[]).append(p)
            self.collections=(self.db_version,groups,artists)
        return self.collections[1:]
    def home(self,x,y,w,h):
        import math
        self.heading(x,y,'홈',x+w-132)
        self.pill(x+w-132,y+1,132,'편집 완료' if self.editing else '위젯 편집',self.home_edit,self.editing,0xe70f)
        if self.editing:
            for i,name in enumerate(self.widgets):
                top=y+70+i*60
                self.card(x,top,w,52)
                self.txt(x+19,top+25,name,15,GREY if name in self.hidden else WHT,True)
                for n,delta in enumerate([-1,1]):
                    xx=x+w-156+44*n
                    if 0<=i+delta<len(self.widgets):
                        self.ico(xx,top+26,0xe74a if delta<0 else 0xe74b,15)
                        self.action(xx-20,top+3,40,46,lambda name=name,d=delta:self.arrange(name,d))
                self.switch(x+w-65,top+26,name not in self.hidden)
                self.action(x+w-82,top,82,52,lambda name=name:self.arrange(name,0))
            self.txt(x,y+70+len(self.widgets)*60+16,'화살표로 순서를 바꾸고 스위치로 표시 여부를 정하세요. 바로 저장됩니다.',13,GREY)
            return
        groups,artists=self.grouped()
        recent=self.recent()
        visible=[n for n in self.widgets if n not in self.hidden]
        if not visible:
            self.empty(x,y,'위젯 편집에서 홈에 표시할 항목을 선택하세요.');return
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
                    if i:self.d.line((xx,top+12,xx,top+60),fill=LINE)
                    self.ico(xx+32,top+35,code,24,CORAL)
                    self.txt(xx+62,top+20,f'{amount:,}',23,WHT,True,w//4-66)
                    self.txt(xx+63,top+49,lbl,13,GREY)
                    self.action(xx,top,w//4,70,lambda pg=pg:self.nav(pg))
                self.d.line((0,top+79,w,top+79),fill=LINE)
            elif name=='최근 활동':
                self.txt(0,top+20,name,21,WHT,True)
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
                        yy=start+ty-self.scroll;self.tilehits.append((x+xx,max(start,yy),x+xx+n,min(h,yy+n+53),label,list(reversed(ps)) if added else p))
                        self.tile(xx,ty,n,p,label,tags(p)[1] or (f'{len(ps)}곡' if added else p.parent.name),bool(tags(p)[1]),fn,(lambda ps=ps:self.start(ps[-1],list(reversed(ps)))) if added else None,index>=0 and p==songs[index])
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
                    self.pic(self.shortcut_art(i,cw,round(font(16,True,True,False).getlength(tr(lbl)))+26),xx,yy,cw,92,12)
                    self.txt(xx+17,yy+26,lbl,16,WHT,True);self.ico(xx+24,yy+66,0xe72a,15)
                    self.action(xx,yy,cw,92,fn)
            top+=heights[name]
        old.paste(self.im.crop((0,self.scroll,w,self.scroll+avail)),(x,start))
        for l,t,r,b,fn in self.areas:
            t=max(start,start+t-self.scroll);b=min(h,start+b-self.scroll)
            if b>t:areas.append((x+l,t,x+r,b,fn))
        self.im,self.d,self.areas=old,draw,areas
        self.scrollmark(x+w,start,h)
    def tile(self,x,y,n,p,label,note,raw,fn,play=None,current=False):
        self.pic(thumb(p,n),x,y,n,n,8)
        self.dot(x+n-26,y+n-26,17,'#16161c')
        self.ico(x+n-26,y+n-26,0xe769 if current and dll.get(1) else 0xe768,14)
        self.txt(x,y+n+19,label,15,WHT,True,n,raw=True)
        self.txt(x,y+n+41,note,13,GREY,False,n,raw=raw)
        self.action(x,y,n,n+53,fn)
        if play:self.action(x+n-48,y+n-48,48,48,play)
    def artists(self,x,y,w,h):
        _,groups=self.grouped()
        self.heading(x,y,'아티스트',x+w)
        if not groups:self.empty(x,y,'아티스트 태그가 있는 곡을 추가하면 여기에 표시됩니다.',lambda:self.importer(False))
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
        self.scrollmark(x+w,y+70,h)
    def autowatch(self):
        before=set(watchdirs);watch()
        if set(watchdirs)!=before:
            folder=Path(watchdirs[-1]);old=set(self.database);new=sorted(p for p in folder.rglob('*') if p.suffix.lower() in extensions and p.is_file() and p not in old)
            songs.extend(new);remember(new);refresh();queue()
            self.nav('앨범')
    def locate(self):
        if index<0:self.notify('재생 중인 곡이 없습니다');return
        self.scroll=max(0,index-1)*64;self.request()
    def rows(self,paths,x,y,w,h):
        if not paths:
            if self.page=='검색':self.empty(x,y-82,'검색 결과가 없습니다. 다른 검색어를 입력해 보세요.')
            else:self.empty(x,y-82,'표시할 곡이 없습니다.',lambda:self.importer(False))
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
            self.action(x,yy,w-94,58,lambda p=p,i=i:self.play_at(i) if self.page=='대기열' else self.start(p,paths) if not songs and self.page!='검색' else self.play_one(p))
            self.action(x+w-94,yy,44,58,lambda p=p:self.like(p))
            self.action(x+w-50,yy,50,58,lambda p=p,i=i:self.track_menu(p,i))
        self.scrollmark(x+w,y,h)
    def like(self,p):
        favorites.symmetric_difference_update({p})
        if p in favorites:db.execute('INSERT OR IGNORE INTO tracks(path) VALUES(?)',(str(p),))
        db.execute('UPDATE tracks SET fav=? WHERE path=?',(int(p in favorites),str(p)));db.commit();refresh()
    def settings(self,x,y,w,h):
        self.heading(x,y,'설정',x+w-150)
        self.pill(x+w-150,y+1,150,'고급 오디오',lambda:self.nav('고급 오디오'),False,0xe9e9)
        roomy=h>y+475
        if roomy:self.section(x,y+70,'오디오 출력')
        top=y+(92 if roomy else 56);step=46 if roomy else 42
        self.card(x,top,w,52)
        self.ico(x+28,top+27,0xe767,19,CORAL)
        self.txt(x+57,top+25,device.get(),15,WHT,True,w-120)
        self.ico(x+w-24,top+27,0xe70d,14,GREY)
        self.action(x,top,w,52,self.devices)
        top+=56
        for i,(name,v) in enumerate([('WASAPI 독점 모드',exclusive),('원본 샘플레이트 사용',auto),('멀티채널 출력',multi),('언어',None)]):
            yy=top+step//2+i*step
            self.txt(x+6,yy,name,15,WHT,True)
            if v is not None:
                self.switch(x+w-52,yy,v.get())
                self.action(x,yy-step//2,w,step,lambda v=v:v.set(not v.get()))
                self.d.line((x,yy+step//2,x+w,yy+step//2),fill=LINE)
                continue
            self.rect(x+w-186,yy-17,180,34,PILL,17)
            for j,(code,label) in enumerate((('ko','한국어'),('en','English'))):
                xx=x+w-184+88*j;on=i18n.lang==code
                if on:self.rect(xx,yy-15,88,30,'#473136',15)
                self.txt(xx+44,yy-1,label,14,CORAL if on else GREY,True,center=True)
                self.action(xx,yy-step//2,88,step,lambda c=code:select_language(c))
        top+=4*step+(14 if roomy else 8);pending=self.pending()
        self.pill(x,top,128,'장치 검색',scan)
        self.pill(x+140,top,128,'지원 형식',showformats)
        self.pill(x+w-134,top,134,'변경 적용',apply,pending)
        self.txt(x,top+58,'바꾼 설정이 아직 적용되지 않았습니다. 변경 적용을 누르세요.' if pending else status['text'],13,CORAL if pending else GREY,False,w)
        top+=80 if roomy else 74
        self.pill(x,top,135,'미니 플레이어',mini)
        self.pill(x+147,top,135,'라이브러리 백업',backup)
        self.pill(x+294,top,135,'사라진 파일 정리',self.tidy)
        self.pill(x+441,top,135,'라이선스',self.credits)
    def pending(self):
        now=(output_ids[device.current()] if 0<=device.current()<len(output_ids) else None,exclusive.get(),auto.get(),multi.get())
        return active and not actual_bits and now!=(current_id,actual_ex,*used)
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
        self.output_popup=tk.Canvas(shell,bg=INK,highlightthickness=0,bd=0,takefocus=True)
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
        self.txt(20,26,'오디오 출력',17,WHT,True)
        self.txt(148,26,str(len(names)),13,GREY,True)
        self.ico(width-71,27,0xe72c,15,GREY)
        self.ico(width-27,27,0xe8bb,13,GREY)
        self.d.line((14,52,width-14,52),fill=EDGE)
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
        self.d.line((15,height-52,width-15,height-52),fill=EDGE)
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
        if volumeSlider['state']=='disabled' and not confirm('고정 볼륨','새 장치에 100% 볼륨으로 출력됩니다. 앰프를 낮췄나요?',True):return
        self.notify(switch_endpoint(i))

    def devices(self):
        scan()
        def pick(i):
            device.current(i);profile();self.request()
        items=[(('✓   ' if i==device.current() else '')+tr(n),lambda i=i:pick(i)) for i,n in enumerate(device['values'])]
        self.popup(items,shell.winfo_rootx()+self.x+20,shell.winfo_rooty()+235,'출력 장치 선택')
    def albums(self,x,y,w,h):
        groups,_=self.grouped()
        if self.album_order!='추가 순':
            by=(lambda g:g[0][0].casefold()) if self.album_order=='앨범' else lambda g:((tags(g[1][0])[1] or '힣').casefold(),g[0][0].casefold())
            groups=dict(sorted(groups.items(),key=by))
        self.heading(x,y,'앨범',x+w-137 if groups else x+w,f'{len(groups):,}장' if groups else '')
        if groups:self.pill(x+w-121,y+1,121,self.album_order,self.order_menu,more=True)
        if not groups:self.empty(x,y,'음악을 추가하면 앨범이 여기에 나타납니다.',lambda:self.importer(True))
        y+=64
        cols=max(3,w//190);n=(w-18*(cols-1))//cols
        step=self.tile_step=n+73;self.scrollmax=max(0,((len(groups)+cols-1)//cols-1)*step)
        row=min(self.scrollmax,self.scroll)//step
        for i,((name,folder),ps) in enumerate(groups.items()):
            xx=x+(i%cols)*(n+18);yy=y+(i//cols-row)*step
            if yy<y:continue
            if yy>=h:break
            self.tilehits.append((xx,yy,xx+n,min(h,yy+n+53),name,list(reversed(ps))))
            self.tile(xx,yy,n,ps[0],name,tags(ps[0])[1] or f'{len(ps)}곡',bool(tags(ps[0])[1]),lambda name=name,ps=ps:self.nav('앨범',(name,list(reversed(ps)))),lambda ps=ps:self.start(ps[-1],list(reversed(ps))),0<=index<len(songs) and songs[index] in ps)
        self.scrollmark(x+w,y,h)
    def playlists(self,x,y,w,h):
        self.heading(x,y,'재생목록',x+w-177)
        self.pill(x+w-177,y+1,177,'현재 대기열 저장',save_list,True)
        names=db.execute("SELECT name,json_array_length(items) FROM lists WHERE name!='@queue' ORDER BY name").fetchall()
        self.scrollmax=max(0,(len(names)+1-max(1,(h-y-70)//60))*60)
        for i,(name,count) in enumerate([('대기열',len(songs))]+names):
            yy=y+70+i*60-self.scroll
            if yy<y+60 or yy>=h:continue
            self.card(x,yy,w,52)
            total=tr(f'{count:,}곡');wide=round(font(13,False,any(ord(c)>255 for c in total),False).getlength(total))
            self.txt(x+19,yy+25,name,15,WHT,True,w-110-wide,raw=i>0);self.txt(x+w-64-wide,yy+25,total,13,GREY,raw=True)
            self.action(x,yy,w,52,lambda n=name,i=i:self.openlist(n,i))
            if i:
                self.txt(x+w-25,yy+22,'•••',13,GREY,True,center=True);self.listhits.append((yy,name))
                self.action(x+w-50,yy,50,52,lambda n=name:self.list_menu(n))
            else:self.ico(x+w-24,yy+26,0xe76c,14,GREY)
        if not names:self.txt(x+2,y+154,'현재 대기열을 저장하거나, 곡 메뉴의 재생목록에 추가를 누르세요.',14,GREY,False,w)
        self.scrollmark(x+w,y+70,h)
    def openlist(self,n,i):
        if i:
            result=db.execute('SELECT items FROM lists WHERE name=?',(n,)).fetchone()
            if result:self.nav('목록 보기',(n,list(map(Path,json.loads(result[0])))))
        else:self.nav('대기열')
    def list_menu(self,name):
        found=db.execute('SELECT items FROM lists WHERE name=?',(name,)).fetchone()
        if not found:return
        paths=list(map(Path,json.loads(found[0])))
        items=[('지금 재생',lambda:self.start(paths[0],paths))] if paths and self.page=='재생목록' else []
        if paths:items+=self.group_items(paths)[:2]
        self.popup(items+[('이름 바꾸기',lambda:self.rename_list(name)),('재생목록 삭제',lambda:self.delete_list(name))],*shell.winfo_pointerxy(),name=name)
    def rename_list(self,name):
        def parse(value):
            new=list_name(value)
            if new!=name and db.execute('SELECT 1 FROM lists WHERE name=?',(new,)).fetchone():raise Refused('같은 이름의 재생목록이 이미 있습니다')
            return new
        def moved(page,group):
            return (new_name,group[1]) if page=='목록 보기' and group and group[0]==name else group
        def store(new):
            nonlocal new_name
            if new==name:return
            new_name=new
            db.execute('UPDATE lists SET name=? WHERE name=?',(new,name));db.commit();lists()
            if picker.get()==name:picker.set(new)
            self.group=moved(self.page,self.group);self.history=[(p,moved(p,g),q,s) for p,g,q,s in self.history]
            self.notify('이름을 바꿨습니다')
        new_name=name
        prompt(tr('이름 바꾸기'),tr('목록 이름'),name,parse,store,'저장')
    def delete_list(self,name):
        if not confirm('재생목록 삭제',tr('“{}” 재생목록을 삭제할까요?\n음악 파일과 현재 대기열은 그대로 남습니다.').replace('{}',name),True):return
        db.execute('DELETE FROM lists WHERE name=?',(name,));db.commit();lists()
        if picker.get()==name:picker.set(tr('저장 목록 / 기록'))
        if self.page=='목록 보기':self.nav('재생목록')
        self.history=[h for h in self.history if not (h[0]=='목록 보기' and h[1] and h[1][0]==name)]
        while self.page=='재생목록' and self.history and self.history[-1][0]=='재생목록':self.history.pop()
        self.notify('재생목록을 삭제했습니다')
    kinds=['Peak','Low shelf','High shelf','Low pass','High pass','Notch']
    def picker_menu(self,options,fn,selected=None,label=''):
        self.popup([(('✓   ' if selected==i else '')+str(n),lambda i=i:fn(i)) for i,n in enumerate(options)],*shell.winfo_pointerxy(),label)
    def number(self,label,current,lo,hi,fn,note=''):
        def parse(value):
            v=float(value)
            if not lo<=v<=hi:raise ValueError
            return v
        def use(v):
            fn(v);self.request()
        prompt(tr(label),(note+'   ·   ' if note else '')+f'{lo:g} ~ {hi:g}',f'{current:g}',parse,use)
    def field(self,x,y,w,label,value,fn,more=False,on=None):
        self.card(x,y,w,61)
        if on is not None:self.switch(x+w-62,y+31,on)
        if more:self.ico(x+w-17,y+40,0xe70d,10,GREY)
        self.txt(x+13,y+17,label,12,GREY,True,w-(82 if on is not None else 22))
        self.txt(x+13,y+40,str(value),15,WHT,True,w-(82 if on is not None else 38 if more else 20))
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
        if confirm('EQ 초기화','모든 밴드를 평탄하게 바꿀까요? 프리앰프는 유지합니다.'):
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
        self.card(x,y,w,gh)
        left=x+44;top=y+20;gw=w-71;span=gh-50
        self.graph=(left,top,gw,span,maxhz)
        def xx(hz):return left+round(gw*math.log(max(20,min(maxhz,hz))/20)/math.log(maxhz/20))
        def yy(v):return top+round((12-max(-12,min(12,v)))*span/24)
        for dbv in [-12,-6,0,6,12]:
            py=yy(dbv);self.txt(x+20,py,str(dbv),11,GREY,center=True)
            self.d.line((left,py,left+gw,py),fill='#5a5966' if not dbv else '#373742')
        for hzmark in (20,50,100,200,500,1000,2000,5000,10000,20000):
            if hzmark>maxhz:break
            px=xx(hzmark)
            self.d.line((px,top,px,top+span),fill='#373742')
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
            self.dot(px,py,a+1,WHT if i==j else '#ac8784');self.dot(px,py,a,CORAL if i==j else '#514553')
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
        fields=[('밴드',f'{i+1} / 32',lambda:self.picker_menu([f'{n+1:02}    {b[0]:g} Hz    {b[1]:+g} dB' for n,b in enumerate(bands)],self.focus_band,i,'밴드'),True),
                ('필터',self.kinds[k],lambda:self.picker_menu(self.kinds,lambda n:self.eq_change(kind=n),k,'필터'),True),
                ('주파수',f'{hz:g} Hz',lambda:self.number('주파수 Hz',hz,1,rate/2-1,lambda v:self.eq_change(hz=v))),
                ('게인',f'{gain:+g} dB' if k<3 else '—',lambda:self.number('게인 dB',gain,-12,12,lambda v:self.eq_change(db=v)) if k<3 else self.notify('이 필터는 게인을 사용하지 않습니다')),
                ('Q',f'{q:g}',lambda:self.number('Q',q,.05,100,lambda v:self.eq_change(q=v))),
                ('적용 채널','전체' if ch<0 else str(ch+1),lambda:self.picker_menu(['전체']+list(range(1,channels+1)),lambda n:(self.eq_change(ch=n-1),self.focus_band(i)),ch+1,'적용 채널'),True)]
        for j,item in enumerate(fields):self.field(x+j*((w+8)//6),y,(w+8)//6-8,*item)
        y+=75
        self.field(x,y,145,'프리앰프',f'{sliders[0].get():+g} dB',lambda:self.number('프리앰프 dB',sliders[0].get(),-12,0,lambda v:(setattr(self,'undo_state',self.eq_state()),self.preamp(v))))
        self.pill(x+163,y+11,110,'밴드 초기화',lambda:self.eq_change(db=0,kind=0,q=1,ch=-1))
        self.pill(x+281,y+11,94,'되돌리기',self.undo_eq,idle=self.undo_state is None)
        self.pill(x+w-232,y+11,110,'EQ 열기',loadeq)
        self.pill(x+w-110,y+11,110,'EQ 저장',saveeq,True)
        if y+87<h:self.txt(x,y+83,'점을 끌어 주파수와 게인을 조절하세요. 휠로 Q를 바꾸고 각 항목을 눌러 값을 입력할 수 있습니다.',13,GREY,False,w)
    def preamp(self,v):
        sliders[0].set(v);dll.set(0,sliders[0].get())
    def sound(self,x,y,w,h):
        right=x+w-(144 if self.module!='파라메트릭 EQ' else 390 if w>=810 else 270)
        self.heading(x,y,'사운드 스튜디오',right,'Direct · DSP 미적용' if actual_bits else f'{rate/1000:g} kHz  ·  {channels} ch')
        if self.module=='파라메트릭 EQ':
            self.pill(x+w-270,y+1,113,'A / B   ·   '+self.eq_slot,self.compare_eq)
            if w>=810:self.pill(x+w-390,y+1,108,'전체 초기화',self.clear_eq)
        self.pill(x+w-144,y+1,144,'보정 우회 중' if bypass else '보정 켜짐',ab,not bypass)
        tabs=['파라메트릭 EQ','컨볼루션','채널 설정','신호 경로','원격 제어']
        for i,tab in enumerate(tabs):
            a=x+i*(w//5);sel=tab==self.module
            self.txt(a+(w//5)//2,y+69,tab,15,CORAL if sel else GREY,True,center=True)
            self.rect(a,y+90,w//5,2,CORAL if sel else LINE,1)
            self.action(a,y+47,w//5,45,lambda name=tab:self.switch_view(name))
        y+=107
        if self.module==tabs[0]:self.draw_eq(x,y,w,h)
        elif self.module==tabs[1]:
            self.card(x,y,w,163)
            self.pic(asset('1.png'),x+19,y+20,124,123,8)
            self.txt(x+166,y+40,'필터 비활성' if not loadedIR or not wet or bypass or actual_bits else '필터 적용 중',13,CORAL,True)
            self.txt(x+166,y+75,Path(loadedIR).name if loadedIR else '임펄스 응답 불러오기',18,WHT,True,w-188)
            self.txt(x+166,y+114,ir['text'] if loadedIR else 'WAV · ZIP · CFG',14,GREY,False,w-185)
            self.pill(x,y+188,145,'필터 변경' if loadedIR else '필터 선택',loadir,True,0xe710)
            if loadedIR:
                self.pill(x+160,y+188,140,'IR 끄기' if wet else 'IR 켜기',irbtn.invoke)
                self.pill(x+w-125,y+188,125,'필터 제거',removeIR)
            self.txt(x,y+269,'현재 출력에 맞는 필터를 자동으로 선택합니다. 필터 이득은 정규화하지 않습니다.',14,GREY,False,w)
        elif self.module==tabs[2]:
            self.route_panel(x,y,w,h)
        elif self.module==tabs[3]:
            self.signal_nodes(self.signal_chain(),x+18,y+20,45,w)
            self.pill(x,y+277,149,'출력 설정',lambda:self.nav('설정'))
        else:
            self.remote_page(x,y,w)
    def remote_page(self,x,y,w):
        self.section(x,y+15,'휴대폰 리모컨')
        self.txt(x,y+45,'휴대폰 브라우저에서 이 PC의 음악을 조작하거나 바로 듣습니다.',14,GREY,False,w-250)
        xx=x+w
        for kind,label in (('tailscale','Tailscale'),('wifi','같은 Wi-Fi')):
            wide=round(font(14,True,any(ord(c)>255 for c in tr(label)),False).getlength(tr(label)));xx-=wide;on=self.link==kind
            self.txt(xx,y+29,label,14,CORAL if on else GREY,True)
            if on:self.rect(xx,y+48,wide,2,CORAL,1)
            if kind in remote:self.dot(xx-11,y+30,4,'#69dabb')
            self.action(xx-20,y+8,wide+28,44,lambda kind=kind:self.pick_link(kind))
            xx-=42
        kind=self.link;wifi=kind=='wifi';y+=72;a=x+225;room=w-241
        installed=wifi or (TAILSCALE/'tailscale.exe').is_file()
        if kind not in remote and not wifi and (signed_out or not installed):
            self.tailscale_guide(x,y,w,installed);return
        self.card(x,y,w,217)
        if kind in remote:
            url=link_url(kind);self.im.paste(self.qr_tile(url),(x+16,y+16))
            self.txt(a,y+25,'휴대폰 카메라로 비추세요',18,WHT,True,room)
            self.txt(a,y+51,'열리지 않으면 Windows 방화벽에서 LUMA를 허용하세요.' if wifi else '열리지 않으면 휴대폰에서 Tailscale이 켜져 있는지 확인하세요.',13,GREY,False,room)
            for k,(label,value) in enumerate([('주소',url.split('/#')[0]),('접속 코드',server.pin)]):
                xx=a+k*min(250,room//2)
                self.txt(xx,y+85,label,12,GREY,True);self.txt(xx,y+107,value,15,WHT,True,min(240,room//2-8),raw=True)
            self.pill(a,y+145,152,'연결 주소 복사',lambda:self.copy_path(url),True)
            self.pill(a+162,y+145,120,'원격 끄기',lambda:unlink(kind))
            return
        self.rect(x+16,y+16,185,185,PILL,10);self.ico(x+108,y+109,0xe701 if wifi else 0xe774,62,CORAL)
        for k,(line,size,color) in enumerate([('같은 Wi-Fi에서 바로 연결',18,WHT),('설치 없이 바로 씁니다. 휴대폰을 이 PC와 같은 공유기에 연결하세요.',13,GREY),('암호화되지 않으니 집처럼 믿을 수 있는 네트워크에서만 켜세요.',13,GREY)] if wifi else
                [('집 밖에서도 연결',18,WHT),('Tailscale이 켜진 휴대폰이라면 어디서나 조작할 수 있습니다.',13,GREY),('내 기기 사이의 연결은 Tailscale이 암호화합니다.',13,GREY)]):
            self.txt(a,y+(25,59,83)[k],line,size,color,k==0,room)
        self.pill(a,y+145,152,'원격 켜기',lambda:link(kind),True)
    def pick_link(self,kind):
        self.link=kind;self.request()
    def tailscale_guide(self,x,y,w,installed):
        self.card(x,y,w,217);self.im.paste(self.qr_tile(TAILSCALE_PAGE),(x+16,y+16))
        a=x+225;room=w-241
        self.txt(a,y+25,'Tailscale에 로그인하세요' if installed else '먼저 Tailscale을 설치하세요',18,WHT,True,room)
        self.txt(a,y+49,'내 기기끼리만 연결해 주는 앱입니다. 처음 한 번만 설정하면 됩니다.',13,GREY,False,room)
        for k,step in enumerate(['PC에 설치','왼쪽 QR 코드로 휴대폰에도 설치','두 기기에서 같은 계정으로 로그인']):
            cy=y+75+k*24;done=installed and k==0
            self.dot(a+10,cy,10,CORAL if done else LINE)
            if done:self.ico(a+10,cy+1,0xe73e,11,INK)
            else:self.txt(a+10,cy-1,str(k+1),12,WHT,True,center=True)
            self.txt(a+31,cy-1,step,14,GREY if done else WHT,not done,room-31)
        self.pill(a,y+145,152,'Tailscale 열기' if installed else 'PC용 다운로드',lambda:open_tailscale(not installed),True)
        self.pill(a+162,y+145,120,'다시 확인',lambda:link('tailscale'))
    @staticmethod
    @lru_cache(2)
    def qr_tile(url):
        im=Image.new('RGB',(185,185),CARD);im.paste(WHT,(0,0),rounded_mask(185,185,10));d=ImageDraw.Draw(im)
        for r,line in enumerate(qr.matrix(url)):
            for c,on in enumerate(line):
                if on:d.rectangle((20+c*5,20+r*5,24+c*5,24+r*5),fill=INK)
        return im
    def route_panel(self,x,y,w,h):
        i=min(self.route_id,channels-1)
        if self.routing is None:self.routing=[[j,0,0,0] for j in range(channels)]
        route=self.routing[i]
        def update(j,v):
            route[j]=v;dll.mapping(i,*route)
        def feed(v):
            cross.set(v);dll.set(11,v/100)
        self.section(x,y+15,'스피커 설정')
        self.txt(x,y+45,'채널별 변경은 현재 출력 세션에 바로 적용됩니다.',14,GREY)
        for k,(name,value,fn) in enumerate([
            ('출력 채널',f'OUT {i+1}',lambda:self.picker_menu(range(1,channels+1),lambda n:setattr(self,'route_id',n),i,'출력 채널')),
            ('입력 채널',f'IN {route[0]+1}',lambda:self.picker_menu(range(1,channels+1),lambda n:update(0,n),route[0],'입력 채널')),
            ('게인',f'{route[1]:+g} dB',lambda:self.number('게인 dB',route[1],-30,6,lambda v:update(1,v))),
            ('지연',f'{route[2]:g} ms',lambda:self.number('지연 ms',route[2],0,100,lambda v:update(2,v))),
            ('위상','반전' if route[3] else '정상',lambda:update(3,1-route[3]))]):
            self.field(x+k*((w+8)//5),y+72,(w+8)//5-8,name,value,fn,k<2)
        self.section(x,y+172,'헤드폰 크로스피드')
        self.txt(x,y+202,'스테레오 출력 전용  ·  700 Hz',14,GREY)
        self.field(x,y+229,(w+8)//5-8,'혼합 강도',f'{cross.get():g}%',lambda:self.number('강도 %',cross.get(),0,100,feed))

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
    def signal_nodes(self,chain,x,y,step,w):
        for i,(label,value) in enumerate(chain):
            cy=y+i*step
            if i<5:self.d.line((x,cy,x,cy+step),fill='#525361',width=2)
            self.rect(x-17,cy-17,35,35,'#373742',12)
            self.ico(x,cy,(0xe8d6,0xe9d9,0xe9e9,0xe767,0xe839,0xe7f4)[i],16,self.signal_color())
            self.txt(x+31,cy-10,label,12,GREY,True)
            self.txt(x+31,cy+9,value,14,WHT,True,w-66,raw=True)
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
        self.txt(20,26,'신호 경로',17,WHT,True)
        self.ico(width-25,26,0xe8bb,13,GREY)
        self.d.line((16,52,width-16,52),fill=EDGE)
        self.signal_nodes(chain,35,82,56,width-18)
        self.d.line((16,391,width-16,391),fill=EDGE)
        self.d.line((204,408,204,431),fill='#474752')
        self.txt(102,418,'상세 경로',14,WHT,True,center=True)
        self.txt(306,418,'출력 장치 선택',14,CORAL,True,center=True)
        panel.photo=ImageTk.PhotoImage(self.im)
        panel.delete('all');panel.create_image(0,0,anchor='nw',image=panel.photo)
        self.im,self.d=saved
    def more_audio(self,x,y,w,h):
        self.heading(x,y,'고급 오디오',x+w-144)
        self.pill(x+w-144,y+1,144,'출력 설정',lambda:self.nav('설정'))
        self.section(x,y+70,'재생 전환')
        def set_combo(box,n):
            box.current(n)
            if box==fade:queue()
        def pick(box):
            self.picker_menu(box['values'],lambda n:set_combo(box,n),box.current())
        cw=(w-8)//2
        self.field(x,y+92,cw,'크로스페이드 · 초',fade.get()+' s',lambda:pick(fade),True)
        self.field(x+cw+8,y+92,cw,'장치 초기화 지연 · 적용 후 반영',delay.get()+' ms',lambda:pick(delay),True)
        self.section(x,y+189,'볼륨 및 출력 방식')
        fixedout=volumeSlider['state']=='disabled'
        self.field(x,y+211,cw,'소프트웨어 볼륨','고정 100%' if fixedout else '가변',lambda:volumeSlider.config(state='normal') if fixedout else fixed())
        def set_direct():
            direct.set(not direct.get());switch()
        self.field(x+cw+8,y+211,cw,'Direct · PCM WAV / DSF DoP','켜짐' if direct.get() else '꺼짐',set_direct,on=direct.get())
        self.txt(x,y+297,'Direct는 DSP와 앱 볼륨을 우회합니다. 전환하기 전에 앰프 볼륨을 낮춰 주세요.',13,GREY,False,w)
        self.pill(x,y+324,132,'DAC 볼륨',hardware)
        self.pill(x+144,y+324,140,'전체 설정 창',self.config)
        self.pill(x+w-134,y+324,134,'변경 적용',apply,True)
    def paint_mini(self,c,p,running):
        saved=self.im,self.d
        self.begin(340,126,CARD)
        self.pic(thumb(p,60) if p else asset('sleeve.png'),0,0,60,60,8)
        self.txt(74,18,(tags(p)[0] or p.stem) if p else '재생 중인 곡 없음',15,WHT,True,262,raw=bool(p))
        self.txt(74,43,(tags(p)[1] or p.parent.name) if p else 'LUMA',13,GREY,False,262,raw=bool(p))
        self.ico(74,100,0xe892,18);self.ico(194,100,0xe893,18)
        self.play_mark(134,100,22,running)
        self.ico(262,100,0xeb52 if p in favorites else 0xeb51,18,CORAL if p in favorites else GREY)
        c.photo=ImageTk.PhotoImage(self.im);c.delete('all');c.create_image(0,0,image=c.photo,anchor='nw')
        self.im,self.d=saved
    def play_mark(self,x,y,r,running):
        self.dot(x,y,r,WHT)
        if running:
            for dx in (-7,2):self.rect(x+dx,y-8,5,16,INK,1)
        else:
            m=Image.new('L',(72,88));ImageDraw.Draw(m).polygon([(8,4),(8,84),(66,44)],fill=255)
            self.im.paste(INK,(x-7,y-11,x+11,y+11),m.resize((18,22),Image.Resampling.LANCZOS))

    def footer(self):
        w=self.w;self.begin(w,96,'#202027');self.off=self.bar;self.foot=[];self.areas=self.foot
        self.d.line((0,0,w,0),fill='#373741')
        p=songs[index] if 0<=index<len(songs) else None
        self.play_mark(100,48,24,dll.get(1))
        self.action(75,22,50,52,self.toggle)
        for xx,ic,fn in [(38,0xe892,lambda:self.step(-1)),(162,0xe893,lambda:self.step(1)),(w-426,0xe8b1,shuffle),(w-382,0xe8ee,self.loop),(w-338,0xe142,lambda:self.nav('대기열'))]:
            self.ico(xx,48 if xx<=162 else 34,ic,20 if xx<=162 else 17,CORAL if (fn==self.loop and repeat.current()) or (xx==w-338 and self.page=='대기열') else WHT)
            self.action(xx-20,26 if xx<=162 else 12,40,44,fn)
        if repeat.current()==1:self.txt(w-369,21,'1',10,CORAL)
        self.d.line((195,18,195,78),fill='#3b3b44')
        self.pic(thumb(p,66) if p else asset('sleeve.png'),218,15,66,66,6)
        self.action(218,12,66,70,lambda:self.open_album(p) if p else self.nav('홈'))
        badge=102 if w>=1080 else 35
        left=w-494-badge
        self.rect(left,17,badge,34,PILL,17)
        dot=left+17
        self.dot(dot,34,5,self.signal_color())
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
        self.rect(sx,70,sw,4,'#505059',2)
        if v:self.rect(sx,70,max(2,int(sw*v)),4,CORAL,2)
        self.d.line((w-300,18,w-300,78),fill='#3b3b44')
        self.ico(w-266,32,0xe9e9,18,CORAL if not bypass and not actual_bits else GREY)
        self.action(w-287,10,41,43,lambda:self.nav('사운드'))
        self.ico(w-266,67,0xed1e,17);self.action(w-286,54,38,32,lyricWindow)
        self.ico(w-218,30,0xe7f4,19)
        self.txt(w-197,29,source if active else '출력 설정',14,WHT,True,162)
        self.ico(w-22,30,0xe70d,12,GREY)
        self.action(w-236,10,230,38,self.output_list)
        self.action(w-236,49,36,37,self.mute);self.ico(w-218,66,0xe767 if volumeSlider.get() else 0xe74f,17)
        self.volbox=(w-193,125);self.action(w-193,52,125,30,'vol')
        fixedout=actual_bits or volumeSlider['state']=='disabled'
        self.rect(w-193,64,125,4,'#505059',2);vw=125 if fixedout else int(125*volumeSlider.get()/100)
        if vw:self.rect(w-193,64,vw,4,GREY if fixedout else WHT,2)
        self.dot(w-193+vw,66,6,WHT)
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


select_language(prefs.get('language') or ('ko' if test or ct.windll.kernel32.GetUserDefaultUILanguage()&1023==18 else 'en'))   # the first start speaks the language of Windows. 18: Korean
threading.Thread(target=read_tags,daemon=True).start()
desk=Desk()
desk.preamp(prefs.get('pre',0));cross.set(prefs.get('feed',0));dll.set(11,cross.get()/100)
if test:
    desk.w=1260;desk.h=810
    desk.c.winfo_width=lambda:1260
    desk.c.winfo_height=lambda:810
    connect();desk.snapshot(data/'preview.png')
    for i in range(4):mode.current(i);layout();app.update()
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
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
    connect();resume();place_window()
    if not songs and desk.database:desk.nav('홈')
    shell.update_idletasks();trim_frame();shell.deiconify();shell.update_idletasks();place_window()
    if prefs.get('zoomed',shell.winfo_screenheight()<880 or shell.winfo_screenwidth()<1280):shell.state('zoomed')
    media=bool(dll.mediaOpen(wrapper()));tick()
    shell.mainloop()
