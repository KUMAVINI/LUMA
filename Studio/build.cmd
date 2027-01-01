@echo off
cd /d "%~dp0"
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
if not exist audio.obj cl /nologo /O2 /MT /c audio.c || exit /b 1
cl /nologo /utf-8 /std:c++17 /O2 /MT /EHsc /LD engine.cpp media.cpp audio.obj /link /out:luma.dll /delayload:mfplat.dll /delayload:mfreadwrite.dll delayimp.lib
