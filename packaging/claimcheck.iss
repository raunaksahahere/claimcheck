; Inno Setup script: builds claimcheck-setup-<version>.exe, installs claimcheck.exe and adds it to PATH,
; so typing `claimcheck` in PowerShell or cmd opens the numbered menu. Build: iscc /DAppVersion=0.2.0 claimcheck.iss
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6F0B9C1E-3B1A-4C55-9E64-0A1B2C3D4E5F}
AppName=claimcheck
AppVersion={#AppVersion}
AppPublisher=raunaksahahere
DefaultDirName={autopf}\claimcheck
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=claimcheck-setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
ChangesEnvironment=yes
LicenseFile=..\LICENSE
ArchitecturesInstallIn64BitMode=x64compatible

[Files]
Source: "..\dist\claimcheck.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\NOTICE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\claimcheck"; Filename: "{app}\claimcheck.exe"

[Registry]
; per-user install writes HKCU, an all-users install (admin) writes HKLM
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Check: NeedsUserPath
Root: HKLM; Subkey: "SYSTEM\CurrentControlSet\Control\Session Manager\Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Check: NeedsMachinePath

[Code]
function InPath(Root: Integer; Key: string): Boolean;
var Paths: string;
begin
  if not RegQueryStringValue(Root, Key, 'Path', Paths) then begin Result := False; exit; end;
  Result := Pos(';' + Uppercase(ExpandConstant('{app}')) + ';', ';' + Uppercase(Paths) + ';') > 0;
end;

function NeedsUserPath: Boolean;
begin
  Result := (not IsAdminInstallMode) and (not InPath(HKCU, 'Environment'));
end;

function NeedsMachinePath: Boolean;
begin
  Result := IsAdminInstallMode and (not InPath(HKLM, 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'));
end;
