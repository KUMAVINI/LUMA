"""Builds the installer with Inno Setup 6. VERSION is the number Windows shows in its list of installed apps."""
import os,subprocess
from pathlib import Path
VERSION='1.0.0'
here=Path(__file__).resolve().parent
def make(name='LUMA'):
    """Another name gives a separate program for the tests, which leaves an installed LUMA alone."""
    places=[here.parent/'packtools'/'inno',*(Path(os.environ.get(k,'-'))/'Inno Setup 6' for k in ('ProgramFiles(x86)','ProgramFiles')),Path(os.environ['LOCALAPPDATA'])/'Programs'/'Inno Setup 6']
    tool=next((p/'ISCC.exe' for p in places if (p/'ISCC.exe').is_file()),None)
    if not tool:print('Inno Setup 6 was not found, so there is no installer: winget install JRSoftware.InnoSetup');return
    subprocess.run([str(tool),'/Qp',f'/DVersion={VERSION}',f'/DName={name}',str(here/'setup.iss')],check=True)
    return here.parent/'dist'/(name+'-Setup.exe')
