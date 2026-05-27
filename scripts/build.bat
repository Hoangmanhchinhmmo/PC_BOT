@echo off
REM Build pipeline: PyInstaller -> Inno Setup
setlocal enableextensions
cd /d %~dp0\..

echo === [1/4] Cài dependencies ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller

echo === [2/4] Đóng gói PyInstaller ===
pyinstaller --noconfirm --onefile --noconsole ^
    --name PCBotAgent ^
    --icon installer\icon.ico ^
    --collect-submodules telegram ^
    --collect-submodules apscheduler ^
    --hidden-import win32timezone ^
    agent\main.py

if errorlevel 1 (
    echo PyInstaller FAILED & exit /b 1
)

echo === [3/4] Kiểm tra ffmpeg & nssm ===
if not exist assets\nssm.exe (
    echo  !! Thiếu assets\nssm.exe ^(tải từ https://nssm.cc^)
    exit /b 2
)
if not exist assets\ffmpeg.exe (
    echo  !! Cảnh báo: thiếu assets\ffmpeg.exe — lệnh /record sẽ không chạy.
)

echo === [4/4] Build Inno Setup ===
set ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" (
    echo Không thấy ISCC.exe — cài Inno Setup 6 từ https://jrsoftware.org/isdl.php
    exit /b 3
)
"%ISCC%" installer\setup.iss

echo === DONE — Output: installer\Output\PCBotAgent_Setup_*.exe ===
endlocal
