from pathlib import Path
import tempfile,subprocess,shutil,os,struct
exe=Path("dist/LUMA.exe")
data=exe.read_bytes()
assert struct.unpack_from('<H',data,struct.unpack_from('<I',data,60)[0]+24+68)[0]==2
print('PE Windows GUI',len(data))
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    standalone=Path(td)/'standalone'
    standalone.mkdir()
    release=standalone/'LUMA.exe'
    shutil.copy2(exe,release)
    env=dict(os.environ,LOCALAPPDATA=td,PATH=os.environ['WINDIR']+'\\System32')
    r=subprocess.run([str(release),'--test'],cwd=standalone,env=env,timeout=60)
    work=root/'LumaStudio'
    if (work/'error.log').exists():raise RuntimeError((work/'error.log').read_text(encoding='utf-8'))
    assert r.returncode==0,r.returncode
    print((work/'selftest.log').read_text(),list(standalone.iterdir()))
    shutil.copy2(work/'preview.png','dist/Luma-home.png')

