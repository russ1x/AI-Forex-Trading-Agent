; Optional Inno Setup installer. Run after desktop_app/build_windows.bat.
#define MyAppName "AI Trading Desk"
#define MyAppVersion "0.4.0"
#define MyAppPublisher "AI Trading Desk"
#define MyAppExeName "AITradingDesk.exe"

[Setup]
AppId={{F430D1BA-4C85-4F16-92CF-14A64D2219C4}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\AI Trading Desk
DefaultGroupName={#MyAppName}
OutputDir=..\installer_output
OutputBaseFilename=AITradingDesk-Setup-{#MyAppVersion}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64

[Files]
Source: "..\dist\AITradingDesk\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\AI Trading Desk"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\AI Trading Desk"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"
