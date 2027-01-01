from pathlib import Path
import importlib.metadata as m,sys,os,subprocess
from installer.make import make
base=Path(sys.base_prefix)
files=[Path('../LICENSE'),Path('../THIRD_PARTY_NOTICES.txt'),base/'LICENSE.txt',base/'tcl/tk8.6/license.terms']
files += [f.locate() for f in m.files('pillow') if 'licenses/LICENSE' in str(f)]
Path('Credits.txt').write_text('\n\n'.join([f.name+'\n'+f.read_text(encoding='utf-8-sig',errors='replace') for f in files]),encoding='utf-8')
env=dict(os.environ,PYTHONPATH=str(Path('packtools').resolve()))
subprocess.run([sys.executable,'-m','PyInstaller','--onefile','--windowed','--noconfirm','--log-level','WARN','--name','LUMA','--icon','design/luma.ico','--add-data','design:design','--add-data','Credits.txt:.','--add-data','Remote.html:.','--add-binary','luma.dll:.','LumaApp.py'],check=True,env=env)
make()

