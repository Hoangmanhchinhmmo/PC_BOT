"""B7 Inventory: /hw /sn /apps /usb /printers /monitors /winver /startup /drivers /bt"""
from __future__ import annotations
import subprocess

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..utils import code_block, run_cmd


async def _ps(script: str, timeout: int = 30) -> str:
    code, out = await run_cmd(
        f'powershell -NoProfile -ExecutionPolicy Bypass -Command "{script}"',
        timeout=timeout,
    )
    return out[:3500] or f"(exit={code})"


@admin_only
@need_target
async def hw_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    script = (
        "$cpu = Get-CimInstance Win32_Processor | Select -First 1 Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed;"
        "$mb  = Get-CimInstance Win32_BaseBoard | Select Manufacturer,Product,SerialNumber;"
        "$bios= Get-CimInstance Win32_BIOS | Select Manufacturer,SMBIOSBIOSVersion,ReleaseDate;"
        "$gpu = Get-CimInstance Win32_VideoController | Select Name,DriverVersion,AdapterRAM;"
        "$ram = Get-CimInstance Win32_PhysicalMemory | Select Capacity,Speed,Manufacturer,PartNumber;"
        "'== CPU =='; $cpu | Format-List; '== MB =='; $mb | Format-List;"
        "'== BIOS =='; $bios | Format-List; '== GPU =='; $gpu | Format-List;"
        "'== RAM =='; $ram | Format-Table -AutoSize"
    )
    out = await _ps(script, timeout=20)
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def sn_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "$cs = Get-CimInstance Win32_ComputerSystem; "
        "$bios = Get-CimInstance Win32_BIOS; "
        "[PSCustomObject]@{Manufacturer=$cs.Manufacturer; Model=$cs.Model; "
        "Serial=$bios.SerialNumber; UUID=(Get-CimInstance Win32_ComputerSystemProduct).UUID} | Format-List"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def apps_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "$keys = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*',"
        "'HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*';"
        "Get-ItemProperty $keys -ErrorAction SilentlyContinue | "
        "Where-Object DisplayName | "
        "Select DisplayName,DisplayVersion,Publisher | "
        "Sort DisplayName | Format-Table -AutoSize | Out-String -Width 200",
        timeout=30,
    )
    # Apps list often > 3500 — paginate first 3500
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def usb_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "Get-PnpDevice -PresentOnly | "
        "Where-Object {$_.InstanceId -like 'USB*' -or $_.Class -in 'USB','HIDClass','DiskDrive','Camera','Image'} | "
        "Select Class,FriendlyName,Status | Sort Class | Format-Table -AutoSize | Out-String -Width 200"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def printers_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "Get-Printer | Select Name,DriverName,PortName,Shared,Published,PrinterStatus | "
        "Format-Table -AutoSize | Out-String -Width 200"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def monitors_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorID -ErrorAction SilentlyContinue | "
        "ForEach-Object {"
        " $name=([System.Text.Encoding]::ASCII.GetString($_.UserFriendlyName) -replace '\\x00','').Trim();"
        " $sn  =([System.Text.Encoding]::ASCII.GetString($_.SerialNumberID) -replace '\\x00','').Trim();"
        " [PSCustomObject]@{Name=$name; Year=$_.YearOfManufacture; Serial=$sn}"
        "} | Format-Table -AutoSize"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def winver_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "$os = Get-CimInstance Win32_OperatingSystem; "
        "$lic = (Get-CimInstance SoftwareLicensingProduct -Filter 'PartialProductKey IS NOT NULL' | "
        "       Where-Object Description -like 'Windows*' | Select -First 1).LicenseStatus;"
        "[PSCustomObject]@{Caption=$os.Caption; Version=$os.Version; Build=$os.BuildNumber; "
        "InstallDate=$os.InstallDate; Arch=$os.OSArchitecture; "
        "LicenseStatus=switch($lic){1{'Licensed'}2{'OOB Grace'}3{'OOT Grace'}4{'Non-Genuine Grace'}5{'Notification'}6{'Extended Grace'}default{'Unknown'}}} | Format-List"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def startup_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "Get-CimInstance Win32_StartupCommand | "
        "Select Name,Command,Location,User | "
        "Format-Table -AutoSize | Out-String -Width 200"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def drivers_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "Get-CimInstance Win32_PnPSignedDriver | "
        "Where-Object DriverDate | "
        "Sort DriverDate -Descending | Select -First 20 DeviceName,DriverVersion,DriverDate | "
        "Format-Table -AutoSize | Out-String -Width 200"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def bt_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    out = await _ps(
        "Get-PnpDevice -Class Bluetooth -PresentOnly -ErrorAction SilentlyContinue | "
        "Select FriendlyName,Status | Format-Table -AutoSize"
    )
    await update.message.reply_text(code_block(out), parse_mode="Markdown")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("hw", hw_cmd))
    app.add_handler(CommandHandler("sn", sn_cmd))
    app.add_handler(CommandHandler("apps", apps_cmd))
    app.add_handler(CommandHandler("usb", usb_cmd))
    app.add_handler(CommandHandler("printers", printers_cmd))
    app.add_handler(CommandHandler("monitors", monitors_cmd))
    app.add_handler(CommandHandler("winver", winver_cmd))
    app.add_handler(CommandHandler("startup", startup_cmd))
    app.add_handler(CommandHandler("drivers", drivers_cmd))
    app.add_handler(CommandHandler("bt", bt_cmd))
