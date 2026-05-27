# Dừng & gỡ service trước khi Inno xoá file.
param([Parameter(Mandatory)] [string]$InstallDir)

$ErrorActionPreference = 'SilentlyContinue'
$nssm = Join-Path $InstallDir 'nssm.exe'
if (Test-Path $nssm) {
    & $nssm stop   PCBotAgent
    & $nssm remove PCBotAgent confirm
}
# Tuỳ chọn: dọn ProgramData (giữ audit log để compliance)
$pd = Join-Path $env:ProgramData 'PCBot'
if (Test-Path $pd) {
    $report = Join-Path ([Environment]::GetFolderPath('Desktop')) 'pcbot_uninstall_report.txt'
    "PCBot Agent uninstalled at $(Get-Date)" | Out-File $report -Encoding utf8
    # Giữ lại audit.log, xoá cache + logs cũ
    Remove-Item (Join-Path $pd 'cache\*') -Recurse -Force -ErrorAction SilentlyContinue
}

# Gỡ Defender exclusion
try {
    Remove-MpPreference -ExclusionPath $InstallDir -ErrorAction SilentlyContinue
    Remove-MpPreference -ExclusionPath $pd -ErrorAction SilentlyContinue
    Remove-MpPreference -ExclusionProcess (Join-Path $InstallDir 'PCBotAgent.exe') -ErrorAction SilentlyContinue
} catch {}
