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
shell.geometry('1040x675');wait()
assert desk.w==desk.c.winfo_width() and abs(desk.w-1040)<=2 and desk.h==675
desk.hit(desk.w-30,43)()
if (data/'error.log').exists():raise Exception((data/'error.log').read_text(encoding='utf-8'))
print('Frame checks passed')
