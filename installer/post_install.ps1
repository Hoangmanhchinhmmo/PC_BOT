# Cấu hình sau khi cài: sinh config.ini, đăng ký service NSSM, Defender exclusion.
param(
    [Parameter(Mandatory)] [string]$InstallDir,
    [Parameter(Mandatory)] [string]$BotToken,
    [Parameter(Mandatory)] [string]$ChatId,
    [Parameter(Mandatory)] [string]$PcName,
    [string]$RegisterService = "1",
    [string]$AddExclusion = "1"
)

$ErrorActionPreference = 'Stop'
$ProgramData = Join-Path $env:ProgramData 'PCBot'
$Cfg = Join-Path $ProgramData 'config.ini'
New-Item -ItemType Directory -Force -Path $ProgramData | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $ProgramData 'logs')  | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $ProgramData 'cache') | Out-Null

@"
[agent]
bot_token = $BotToken
admin_chat_ids = $ChatId
monitor_channel_id =
pc_name = $($PcName.ToLower())
heartbeat_seconds = 300
rate_limit_per_min = 30
unsafe_shell = false
allow_webcam = true
allow_mic = true
show_tray_icon = true
notify_user_on_capture = true

[aliases]
excel = C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE
chrome = C:\Program Files\Google\Chrome\Application\chrome.exe
"@ | Out-File -FilePath $Cfg -Encoding utf8 -Force

Write-Host "config.ini written -> $Cfg"

# Defender exclusion (best-effort)
if ($AddExclusion -eq '1') {
    try {
        Add-MpPreference -ExclusionPath $InstallDir -ErrorAction SilentlyContinue
        Add-MpPreference -ExclusionPath $ProgramData -ErrorAction SilentlyContinue
        Add-MpPreference -ExclusionProcess (Join-Path $InstallDir 'PCBotAgent.exe') -ErrorAction SilentlyContinue
        Write-Host "Defender exclusions added."
    } catch { Write-Host "Defender exclusion skipped: $_" }
}

# Service via NSSM
if ($RegisterService -eq '1') {
    $nssm = Join-Path $InstallDir 'nssm.exe'
    $exe  = Join-Path $InstallDir 'PCBotAgent.exe'
    if (-not (Test-Path $nssm)) { throw "nssm.exe missing in $InstallDir" }

    & $nssm stop    PCBotAgent 2>$null | Out-Null
    & $nssm remove  PCBotAgent confirm 2>$null | Out-Null

    & $nssm install PCBotAgent $exe
    & $nssm set     PCBotAgent AppDirectory $InstallDir
    & $nssm set     PCBotAgent DisplayName "PCBot Agent"
    & $nssm set     PCBotAgent Description "Quản trị PC nội bộ qua Telegram (đã có sự đồng ý)"
    & $nssm set     PCBotAgent Start SERVICE_AUTO_START
    & $nssm set     PCBotAgent AppStdout (Join-Path $ProgramData 'logs\stdout.log')
    & $nssm set     PCBotAgent AppStderr (Join-Path $ProgramData 'logs\stderr.log')
    & $nssm set     PCBotAgent AppRotateFiles 1
    & $nssm set     PCBotAgent AppRotateBytes 10485760
    & $nssm set     PCBotAgent AppExit Default Restart
    & $nssm set     PCBotAgent AppRestartDelay 5000

    Start-Service PCBotAgent
    Write-Host "Service PCBotAgent installed & started."
}
