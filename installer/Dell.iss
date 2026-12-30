#ifndef Bundle
  #error Bundle is required
#endif

[Setup]
AppId={{49C85DA8-3D67-46C9-9D24-CCE70D21F930}
AppName=KR DevToolkit by Dell
AppVersion=0.1.4
AppPublisher=GallenteProt
DefaultDirName={localappdata}\Programs\KR DevToolkit by Dell
DefaultGroupName=KR DevToolkit by Dell
UninstallDisplayIcon={app}\KRDevToolkitDell.exe
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=KR-DevToolkit-by-Dell-0.1.4-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
UsePreviousAppDir=no

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "{#Bundle}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\KR DevToolkit by Dell"; Filename: "{app}\KRDevToolkitDell.exe"
