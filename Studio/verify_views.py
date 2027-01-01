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
connect()
preview='--preview' in sys.argv
if preview:Path('ui-work').mkdir(exist_ok=True)
if '--english' in sys.argv:select_language('en')
def shot(n):
    if '--english' in sys.argv:n='en-'+n
    if preview:desk.snapshot(Path('ui-work')/(n+'.png'))
    else:desk.render()
shot('home')
desk.nav('사운드')
desk.focus_band(2);desk.eq_change(hz=1000,db=6,q=1,ch=0)
buf=(ct.c_double*301)()
dll.eqCurve(0,301,buf)
assert abs(buf[170]-6)<.01,buf[170]
dll.eqCurve(1,301,buf)
assert max(buf)==0
desk.eq_change(ch=-1)
desk.focus_band(0);desk.eq_change(db=3,kind=1)
desk.focus_band(1);desk.eq_change(db=-4)
desk.focus_band(2)
shot('eq')
desk.compare_eq();desk.eq_change(db=-5);desk.compare_eq();assert bands[2][1]==6
desk.compare_eq();assert bands[2][1]==-5
desk.eq_change(db=4);desk.undo_eq();assert bands[2][1]==-5
desk.dismiss()
l,t,w,h,m=desk.graph
desk.drag_eq(l,t+h)
assert bands[2][:2]==[20,-12],bands[2]
for module in ('컨볼루션','채널 설정','신호 경로','원격 제어'):
    desk.module=module;shot(module)
desk.nav('홈');desk.home_edit();shot('widgets')
desk.arrange('최근 활동',-1);assert desk.widgets[0]=='최근 활동'
desk.arrange('최근 활동',1);desk.home_edit()
for i,name in enumerate(['Sea of Light','Amber','First Light','분홍빛 오후','After Hours','Quiet Rooms','Midnight','Cold Air']):
    path=Path('Album '+str(i))/f'{name}.wav'
    db.execute('INSERT INTO tracks VALUES(?,?,?,?)',(str(path),i%2,8-i,100-i))
db.commit()
desk.activity(0);shot('activity')
desk.activity(1);desk.page_activity(5);desk.render()
assert desk.tile_start>0
desk.nav('아티스트');desk.render()
desk.nav('고급 오디오');desk.render()
desk.c.winfo_width=lambda:960
desk.c.winfo_height=lambda:610
desk.nav('사운드')
for tab in ['파라메트릭 EQ','신호 경로','컨볼루션','채널 설정','원격 제어']:
    desk.module=tab;desk.render()
    assert all(b<=desk.bar for a,t,r,b,fn in desk.targets if t>=190),tab
# Remote page without Tailscale, signed out, and connected.
found=TAILSCALE;TAILSCALE=Path(temp_root.name)/'Tailscale'
network();assert remote is None and signed_out and desk.notice
shot('remote-missing');assert all(b<=desk.bar for a,t,r,b,fn in desk.targets if t>=190)
TAILSCALE.mkdir();(TAILSCALE/'tailscale.exe').write_bytes(b'')
network();assert remote is None and signed_out
shot('remote-signed-out');assert all(b<=desk.bar for a,t,r,b,fn in desk.targets if t>=190)
TAILSCALE=found;remote=object();remote_url='http://100.101.102.103:8765/#'+server.pin
shot('remote-on');assert all(b<=desk.bar for a,t,r,b,fn in desk.targets if t>=190)
remote=None
close()
print('Filter response, channels, drag, home and DSP panels OK')
