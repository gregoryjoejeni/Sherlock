#define MyAppName "Sherlock"
#define MyAppVersion "0.3.0"
[Setup]
AppId={{B3F1C3B2-7D7A-4B1A-9C5D-1E8A0D5C0300}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\Sherlock
DefaultGroupName=Sherlock
OutputDir=dist-installer
OutputBaseFilename=Sherlock-Setup-0.3.0
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
[Files]
Source: "..\dist\Sherlock.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\Sherlock"; Filename: "{app}\Sherlock.exe"
Name: "{autostart}\Sherlock"; Filename: "{app}\Sherlock.exe"
[Run]
Filename: "{app}\Sherlock.exe"; Description: "Launch Sherlock"; Flags: postinstall nowait
