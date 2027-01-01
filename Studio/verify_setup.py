"""The installer, built under another name so that an installed LUMA stays as it is: install, shortcuts, start, running program, update, removal."""
import ctypes as ct,os,subprocess,tempfile,time,winreg
from pathlib import Path
from installer.make import make,VERSION
NAME='LUMA Setup Test';setup=make(NAME);assert setup,'Inno Setup 6 is needed'
def folder(csidl):
    b=ct.create_unicode_buffer(260);ct.windll.shell32.SHGetFolderPathW(None,csidl,None,0,b);return Path(b.value)
desktop,start=(folder(i)/(NAME+'.lnk') for i in (0x10,0x02));library=folder(0x1c)/'LumaStudio';had=library.exists()
key='Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\KUMAVINI.'+NAME+'_is1'
def listed():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as k:return {n:winreg.QueryValueEx(k,n)[0] for n in ('DisplayName','DisplayVersion','Publisher')}
    except OSError:return None
def target(link):
    return subprocess.run(['powershell','-NoProfile','-Command',f"(New-Object -ComObject WScript.Shell).CreateShortcut('{link}').TargetPath"],capture_output=True,text=True).stdout.strip()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
    place=Path(temp)/'설치 폴더';exe=place/'LUMA.exe'
    def install(*more):return subprocess.run([str(setup),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',f'/DIR={place}',*more],timeout=60).returncode
    def remove():return subprocess.run([str(place/'unins000.exe'),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART'],timeout=60).returncode
    try:
        assert install()==0 and exe.read_bytes()==Path('dist/LUMA.exe').read_bytes()
        assert listed()==dict(DisplayName=NAME,DisplayVersion=VERSION,Publisher='KUMAVINI')
        for link in (desktop,start):assert link.is_file() and os.path.samefile(target(link),exe)
        assert subprocess.run([str(exe),'--test'],env=dict(os.environ,LOCALAPPDATA=temp),timeout=60).returncode==0 and not (Path(temp)/'LumaStudio'/'error.log').exists()
        # While the program runs it is neither replaced nor removed.
        running=ct.windll.kernel32.CreateMutexW(None,False,NAME+'.running')
        assert install()!=0 and remove()!=0 and exe.is_file();ct.windll.kernel32.CloseHandle(running)
        # An update goes over the old version. Without the task there is no shortcut on the desktop.
        exe.write_bytes(b'old');desktop.unlink();assert install('/TASKS=')==0 and exe.stat().st_size>10**7 and not desktop.exists()
        assert install('/TASKS=desktop')==0 and desktop.is_file()
    finally:
        if (place/'unins000.exe').exists():
            remove();end=time.time()+15
            while place.exists() and time.time()<end:time.sleep(.2)
    assert not any(p.exists() for p in (place,desktop,start)) and listed() is None and library.exists()==had
setup.unlink()
print('Installer: install, shortcuts, update, running program and removal OK')
