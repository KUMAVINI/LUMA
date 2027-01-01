; Installs LUMA for the current user, without administrator rights. make.py gives the name and the version.
; The library and the settings in %LOCALAPPDATA%\LumaStudio are never touched, also not when LUMA is removed.
[Setup]
AppId=KUMAVINI.{#Name}
AppName={#Name}
AppVersion={#Version}
AppVerName={#Name} {#Version}
AppPublisher=KUMAVINI
AppPublisherURL=https://github.com/KUMAVINI/LUMA
VersionInfoVersion={#Version}
AppMutex={#Name}.running
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#Name}
DisableProgramGroupPage=yes
DisableReadyPage=yes
ShowLanguageDialog=no
OutputDir=..\dist
OutputBaseFilename={#Name}-Setup
SetupIconFile=..\design\luma.ico
UninstallDisplayIcon={app}\LUMA.exe
UninstallDisplayName={#Name}
WizardStyle=modern dark hidebevels
WizardBackColor=#111116
WizardImageFile=side.png
WizardSmallImageFile=mark.png
WizardSmallImageBackColor=#111116

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ko"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktop"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\LUMA.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\LUMA.exe"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\LUMA.exe"; Tasks: desktop

[Run]
Filename: "{app}\LUMA.exe"; Description: "{cm:LaunchProgram,{#Name}}"; Flags: nowait postinstall skipifsilent
