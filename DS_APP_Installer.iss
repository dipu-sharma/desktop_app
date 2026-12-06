; Inno Setup Script for DS_APP
[Setup]
AppId={{DS_APP_Management_System_2026}}
AppName=DS_APP
AppVersion=1.0.0
AppPublisher=YourCompany
DefaultDirName={autopf}\DS_APP
DefaultGroupName=DS_APP
AllowNoIcons=yes
; Output folder for the installer
OutputDir=installer_output
OutputBaseFilename=DS_APP_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; The main executable from your dist folder
Source: "dist\DS_APP.exe"; DestDir: "{app}"; Flags: ignoreversion
; If you have other files that ARE NOT bundled, add them here. 
; But since you used --onefile, usually only the .exe is needed.

[Icons]
Name: "{group}\DS_APP"; Filename: "{app}\DS_APP.exe"
Name: "{group}\{cm:UninstallProgram,DS_APP}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\DS_APP"; Filename: "{app}\DS_APP.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\DS_APP.exe"; Description: "{cm:LaunchProgram,DS_APP}"; Flags: nowait postinstall skipifsilent
