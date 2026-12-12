; Inno Setup recipe: turns dist\KurrentReader into KurrentReader-Setup.exe
#define AppName "Kurrent Reader"
#define AppVersion "1.0"

[Setup]
AppId={{6E0B8A5A-4C1D-4E55-9B0B-7A3F2C1D9E10}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\KurrentReader
DefaultGroupName={#AppName}
; Installs for the current user only, so no administrator password is needed
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=installer
OutputBaseFilename=KurrentReader-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\KurrentReader.exe
Compression=lzma2/normal
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\KurrentReader\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\KurrentReader.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\KurrentReader.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\KurrentReader.exe"; Description: "Start {#AppName}"; Flags: nowait postinstall skipifsilent
