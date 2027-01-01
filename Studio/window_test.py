from pathlib import Path
import tempfile,os,sys
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['LOCALAPPDATA']=tmp.name
s=Path('LumaApp.py').read_text(encoding='utf-8')
exec(s[:s.rindex('    shell.mainloop()')])
sys.excepthook=sys.__excepthook__
def wait():
    for _ in range(15):
        shell.update();time.sleep(.02)
    print(shell.state(),desk.w,desk.h,hex(user.GetWindowLongW(wrapper(),-16)&0xffffffff))
    assert not user.GetWindowLongW(wrapper(),-16)&0xc00000
wait()
if shell.state()=='zoomed':zoom();wait()
assert shell.state()=='normal'
desk.hit(desk.w-70,43)();wait()
assert user.IsZoomed(wrapper())
zoom();wait()
assert not user.IsZoomed(wrapper())
desk.hit(desk.w-110,43)();wait()
assert user.IsIconic(wrapper())
shell.deiconify();wait()
assert not user.IsIconic(wrapper())
shell.geometry('1260x810');wait()
for side in (True,False):
    if not side:
        shell.geometry('1040x675');wait()
        assert desk.w==desk.c.winfo_width() and abs(desk.w-1040)<=2 and desk.h==675
    x,y=(50,desk.bar-44) if side else (desk.w-144,desk.bar+30)
    desk.c.event_generate('<ButtonPress-1>',x=x,y=y)
    desk.c.event_generate('<ButtonRelease-1>',x=x,y=y)
    wait()
    popup=desk.output_popup
    assert popup is not None and popup.winfo_ismapped()
    popup.event_generate('<Escape>');wait()
    assert desk.output_popup is None
    old_page=desk.page
    desk.c.event_generate('<ButtonPress-1>',x=desk.w-510,y=desk.bar+34)
    desk.c.event_generate('<ButtonRelease-1>',x=desk.w-510,y=desk.bar+34)
    wait()
    panel=desk.output_popup
    assert panel.winfo_ismapped() and desk.page==old_page
    volumeSlider.set(17 if side else 23);wait()
    assert panel.signal_state[0][3][1]==('17%' if side else '23%')
    panel.event_generate('<Button-1>',x=308 if side else 90,y=419)
    wait()
    if side:
        assert desk.output_popup.winfo_ismapped() and desk.page==old_page
        desk.dismiss_outputs()
    else:assert desk.module=='신호 경로' and desk.page=='사운드'
desk.hit(desk.w-30,43)()
if (data/'error.log').exists():raise Exception((data/'error.log').read_text(encoding='utf-8'))
print('Frame checks passed')
