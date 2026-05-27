# assets/ — binary phụ thuộc cần copy thủ công

Inno Setup script và `scripts/build.bat` sẽ tìm các file dưới đây. Chúng không
được commit vào repo do vấn đề license/dung lượng.

| File          | Bắt buộc? | Nguồn                                                                 | Ghi chú |
|---------------|-----------|-----------------------------------------------------------------------|---------|
| `nssm.exe`    | ✅        | https://nssm.cc/release/nssm-2.24.zip → `win64\nssm.exe`              | Để đăng ký Windows service (post_install.ps1) |
| `ffmpeg.exe`  | ⚠️ optional | https://www.gyan.dev/ffmpeg/builds/ (essentials build) → `bin\ffmpeg.exe` | Cần cho `/record`. Nếu thiếu thì lệnh báo lỗi. |
| `nircmd.exe`  | ⚠️ optional | https://www.nirsoft.net/utils/nircmd.html                            | Cần cho `/volume`. Có thể thay bằng PowerShell CoreAudioApi sau. |

# installer/icon.ico

`installer/setup.iss` reference `SetupIconFile=icon.ico` và `pyinstaller --icon installer\icon.ico`.
Cần copy 1 file `.ico` (32×32 + 256×256 multi-size) vào `installer\icon.ico`.

Bạn có thể generate nhanh từ PNG bằng:
```
magick convert logo.png -define icon:auto-resize=16,32,48,64,256 installer\icon.ico
```
(yêu cầu ImageMagick). Hoặc tải tạm 1 icon free từ icon-icons.com.

# Kiểm tra trước khi build

```powershell
Get-ChildItem assets\*.exe, installer\icon.ico | Format-Table Name,Length
```

# Build thử (cần Python 3.11 + Inno Setup 6)

```bat
scripts\build.bat
```

Output: `installer\Output\PCBotAgent_Setup_1.0.0.exe`

# Cài silent (lab test, KHÔNG silent ngoài production để CONSENT.txt hiện đúng)

```bat
PCBotAgent_Setup_1.0.0.exe /VERYSILENT /TOKEN=123:abc /CHAT=12345 /PCNAME=pc01 /SVC=1 /EXCL=1
```
