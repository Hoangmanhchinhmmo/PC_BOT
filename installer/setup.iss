; ============================================================
;  PCBot Agent — Inno Setup script
;  Build:  ISCC.exe installer\setup.iss
;  Yêu cầu: PyInstaller đã sinh dist\PCBotAgent.exe
; ============================================================

#define AppName       "PCBot Agent"
#define AppShortName  "PCBot"
#define AppVersion    "1.0.0"
#define AppPublisher  "Internal IT"
#define AppExe        "PCBotAgent.exe"
#define ServiceName   "PCBotAgent"

[Setup]
AppId={{9E5A0C2C-2C8B-4A1F-A1D2-PCBOTAGENT0001}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppShortName}
DefaultGroupName={#AppShortName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=Output
OutputBaseFilename=PCBotAgent_Setup_{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
ArchitecturesAllowed=x64
UninstallDisplayIcon={app}\{#AppExe}
WizardStyle=modern
SetupIconFile=icon.ico
LicenseFile=EULA.txt
InfoBeforeFile=CONSENT.txt
CloseApplications=force
RestartIfNeededByRun=no

[Languages]
Name: "vi"; MessagesFile: "compiler:Languages\Vietnamese.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\dist\{#AppExe}";   DestDir: "{app}"; Flags: ignoreversion
Source: "..\assets\nssm.exe";  DestDir: "{app}"; Flags: ignoreversion
Source: "post_install.ps1";    DestDir: "{app}"; Flags: ignoreversion
Source: "pre_uninstall.ps1";   DestDir: "{app}"; Flags: ignoreversion
Source: "icon.ico";            DestDir: "{app}"; Flags: ignoreversion
Source: "CONSENT.txt";         DestDir: "{app}"; Flags: ignoreversion isreadme
; ffmpeg tuỳ chọn (cho /record). Đặt sẵn trong assets\ffmpeg.exe nếu có.
Source: "..\assets\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Dirs]
Name: "{commonappdata}\PCBot";        Permissions: users-modify
Name: "{commonappdata}\PCBot\logs";   Permissions: users-modify
Name: "{commonappdata}\PCBot\cache";  Permissions: users-modify

[Icons]
Name: "{group}\Gỡ {#AppShortName}"; Filename: "{uninstallexe}"

[Tasks]
Name: "defender_exclude"; Description: "Thêm exclusion cho Windows Defender (khuyến nghị)"; GroupDescription: "Tuỳ chọn cài đặt:"
Name: "autostart";        Description: "Đăng ký service tự khởi động";                       GroupDescription: "Tuỳ chọn cài đặt:"; Flags: checkedonce

[Run]
; Sinh config.ini từ tham số dòng lệnh (silent install) hoặc wizard
Filename: "{cmd}"; \
    Parameters: "/C powershell -ExecutionPolicy Bypass -File ""{app}\post_install.ps1"" -InstallDir ""{app}"" -BotToken ""{code:GetBotToken}"" -ChatId ""{code:GetChatId}"" -PcName ""{code:GetPcName}"" -RegisterService {code:GetSvcFlag} -AddExclusion {code:GetExclFlag}"; \
    StatusMsg: "Đang cấu hình service & config…"; Flags: runhidden waituntilterminated

[UninstallRun]
Filename: "{cmd}"; \
    Parameters: "/C powershell -ExecutionPolicy Bypass -File ""{app}\pre_uninstall.ps1"" -InstallDir ""{app}"""; \
    Flags: runhidden waituntilterminated

; ============================================================
;  Code section: wizard nhập token + parse tham số CLI
; ============================================================
[Code]
var
  PageCfg: TInputQueryWizardPage;
  CliBotToken, CliChatId, CliPcName: string;
  CliSilentSvc, CliSilentExcl: string;

function ParamValue(const Name: string; const Default: string): string;
var
  i: Integer; p: string;
begin
  Result := Default;
  for i := 1 to ParamCount do begin
    p := ParamStr(i);
    if Pos('/' + Name + '=', UpperCase(p)) = 1 then begin
      Result := Copy(p, Length(Name) + 3, MaxInt);
      Exit;
    end;
  end;
end;

procedure InitializeWizard;
begin
  CliBotToken    := ParamValue('TOKEN', '');
  CliChatId      := ParamValue('CHAT', '');
  CliPcName      := ParamValue('PCNAME', GetComputerNameString());
  CliSilentSvc   := ParamValue('SVC', '1');
  CliSilentExcl  := ParamValue('EXCL', '1');

  PageCfg := CreateInputQueryPage(wpSelectTasks,
    'Cấu hình PCBot', 'Nhập thông tin Telegram bot',
    'Thông tin này sẽ lưu vào C:\ProgramData\PCBot\config.ini');
  PageCfg.Add('Bot Token (từ @BotFather):', False);
  PageCfg.Add('Admin Chat ID (số, dùng @userinfobot để lấy):', False);
  PageCfg.Add('Tên định danh PC (mặc định = hostname):', False);
  PageCfg.Values[0] := CliBotToken;
  PageCfg.Values[1] := CliChatId;
  PageCfg.Values[2] := CliPcName;
end;

function GetBotToken(Param: string): string;
begin
  if WizardSilent then Result := CliBotToken else Result := PageCfg.Values[0];
end;
function GetChatId(Param: string): string;
begin
  if WizardSilent then Result := CliChatId else Result := PageCfg.Values[1];
end;
function GetPcName(Param: string): string;
begin
  if WizardSilent then Result := CliPcName else Result := PageCfg.Values[2];
end;
function GetSvcFlag(Param: string): string;
begin
  if IsTaskSelected('autostart') then Result := '1' else Result := '0';
end;
function GetExclFlag(Param: string): string;
begin
  if IsTaskSelected('defender_exclude') then Result := '1' else Result := '0';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = PageCfg.ID) then begin
    if Trim(PageCfg.Values[0]) = '' then begin
      MsgBox('Bot token không được rỗng.', mbError, MB_OK); Result := False; Exit;
    end;
    if Trim(PageCfg.Values[1]) = '' then begin
      MsgBox('Admin chat_id không được rỗng.', mbError, MB_OK); Result := False; Exit;
    end;
  end;
end;
