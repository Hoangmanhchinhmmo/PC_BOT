# PC_BOT — Hướng dẫn triển khai

## 1. Chuẩn bị môi trường build (1 máy IT)

| Thành phần                | Tải về                                                                    |
|---------------------------|---------------------------------------------------------------------------|
| Python 3.11 (x64)         | https://www.python.org/downloads/release/python-3119/                     |
| Inno Setup 6              | https://jrsoftware.org/isdl.php                                           |
| NSSM (Non-Sucking SvcMgr) | https://nssm.cc/download → `nssm.exe` x64 → bỏ vào `assets\nssm.exe`     |
| FFmpeg static x64         | https://www.gyan.dev/ffmpeg/builds/ → `ffmpeg.exe` → `assets\ffmpeg.exe`  |
| (tuỳ chọn) NirCmd         | https://www.nirsoft.net/utils/nircmd.html → `assets\nircmd.exe`           |

## 2. Tạo Telegram bot

1. Mở Telegram, chat với `@BotFather` → `/newbot` → đặt tên → lấy **BOT_TOKEN**.
2. Chat với `@userinfobot` → lấy **CHAT_ID** của bạn (admin).
3. (Tuỳ chọn) Tạo channel riêng cho heartbeat: thêm bot vào, lấy `channel_id` (số âm).

## 3. Build installer

```bat
git clone <repo>  D:\CODE_2026\PC_BOT
cd D:\CODE_2026\PC_BOT
scripts\build.bat
```

Output: `installer\Output\PCBotAgent_Setup_1.0.0.exe`

## 4. Cài đặt trên 1 PC (wizard)

Double-click `PCBotAgent_Setup_1.0.0.exe` (cần Admin):
- Đọc EULA & CONSENT → I Agree
- Tích "Đăng ký service" + "Defender exclusion"
- Nhập BOT_TOKEN, CHAT_ID, PC_NAME (mặc định = hostname)
- Finish → service `PCBotAgent` chạy.

Kiểm tra:
- `services.msc` → tìm "PCBot Agent" → đang Running.
- Trên Telegram, chat với bot, gõ `/whoami`.
- Gõ `/info <pc_name>` xem có trả về.

## 5. Triển khai hàng loạt (silent)

Tạo file batch để IT push qua GPO / SCCM / Intune:

```bat
PCBotAgent_Setup_1.0.0.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART ^
  /TOKEN=123456:ABC-DEF... ^
  /CHAT=987654321 ^
  /PCNAME=%COMPUTERNAME% ^
  /SVC=1 /EXCL=1
```

Tham số dòng lệnh:
| Flag         | Ý nghĩa                                  |
|--------------|------------------------------------------|
| `/TOKEN=`    | Bot token (bắt buộc)                     |
| `/CHAT=`     | Admin chat_id (bắt buộc)                 |
| `/PCNAME=`   | Tên PC (mặc định: %COMPUTERNAME%)        |
| `/SVC=1`     | Đăng ký Windows service                  |
| `/EXCL=1`    | Thêm Defender exclusion                  |

## 6. Sửa cấu hình sau cài

File: `C:\ProgramData\PCBot\config.ini`

Sau khi sửa, restart service:
```powershell
Restart-Service PCBotAgent
```

## 7. Gỡ cài đặt

- Settings → Apps → "PCBot Agent" → Uninstall, **hoặc**
- Từ Telegram: `/restart_agent <pc>` rồi IT chạy uninstall MSI từ xa.

## 8. Lưu ý bảo mật quan trọng

| Rủi ro                          | Khuyến nghị                                                                |
|---------------------------------|----------------------------------------------------------------------------|
| Bot token lọt ra ngoài          | Token = quyền điều khiển toàn bộ PC. Đổi token ngay nếu nghi lộ.           |
| 1 token dùng cho nhiều PC       | Đúng thiết kế. Nhưng giới hạn admin_chat_ids để chỉ IT điều khiển.         |
| Anti-virus diệt agent           | Bật Defender exclusion lúc cài; với AV bên thứ 3, thêm thủ công.           |
| Hỏng config → service crash loop| NSSM throttle 5s/lần. Sửa config.ini → Restart-Service.                    |
| Mất internet                    | Agent tự retry. Telegram queue lệnh trong 24h.                             |
| GDPR / Luật lao động VN         | Có CONSENT.txt + audit log. Không bật stealth. Không scrape browser data.  |

## 9. Roadmap

- v1.1: thêm web dashboard nội bộ (Flask) song song bot.
- v1.2: tự phát hiện app cấm (game) → kill + thông báo HR.
- v1.3: ký số binary bằng EV certificate (giảm SmartScreen warning).
- v1.4: nhóm PC (department), broadcast lệnh theo phòng ban.
