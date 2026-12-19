; Script Inno Setup : crée l'installeur Windows AstroStack-Setup-<version>.exe
; Compilé par la CI avec : ISCC /DAppVersion=<version> packaging\astrostack.iss
;
; La CI ajoute /DFileVersion=<__version__> (version numérique des propriétés de l'exe) et fait
; signer l'installeur ensuite par SignPath ; le désinstalleur n'est alors pas signé.
;
; Signature locale avec son propre certificat (installeur ET désinstalleur) : passer en plus
;   /DSignToolName=astrosign "/Sastrosign=pwsh -NoProfile -ExecutionPolicy Bypass -File <...>\sign_windows.ps1 $f"
; Sans /DSignToolName, rien n'est signé et la compilation locale fonctionne sans certificat.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppName=AstroStack
AppVersion={#AppVersion}
AppPublisher=David Sanchez
DefaultDirName={autopf}\AstroStack
DefaultGroupName=AstroStack
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=AstroStack-Setup-{#AppVersion}
SetupIconFile=build\icon.ico
UninstallDisplayIcon={app}\AstroStack.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
#ifdef FileVersion
; Version numérique (__version__) dans les propriétés de l'installeur : SignPath vérifie
; ProductName (= AppName) et ProductVersion avant de signer.
VersionInfoVersion={#FileVersion}
VersionInfoTextVersion={#FileVersion}
VersionInfoProductVersion={#FileVersion}
VersionInfoProductTextVersion={#FileVersion}
#endif
VersionInfoProductName=AstroStack
#ifdef SignToolName
SignTool={#SignToolName}
SignedUninstaller=yes
#endif

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer une icône sur le Bureau / Create a desktop icon"; GroupDescription: "Raccourcis / Shortcuts:"

[Files]
Source: "..\dist\AstroStack\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\AstroStack"; Filename: "{app}\AstroStack.exe"
Name: "{autodesktop}\AstroStack"; Filename: "{app}\AstroStack.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\AstroStack.exe"; Description: "Lancer AstroStack / Launch AstroStack"; Flags: nowait postinstall skipifsilent
