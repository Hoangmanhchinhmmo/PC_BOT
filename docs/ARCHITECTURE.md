# PC_BOT — Kiến trúc tổng thể

## 1. Mục tiêu
Hệ thống agent cài trên các PC văn phòng (đã được người dùng đồng ý), điều khiển qua **một bot Telegram duy nhất**. Admin gõ lệnh trong Telegram → agent thực thi trên PC tương ứng và trả kết quả (text / ảnh / video / file) ngược lại.

> Phạm vi: monitoring nội bộ hợp pháp trên máy thuộc sở hữu của tổ chức, có sự đồng ý của người dùng. Không phải spyware.

---

## 2. Topology

```
                  ┌──────────────────────┐
                  │   Telegram Bot API   │
                  └──────────┬───────────┘
                             │ HTTPS (long-polling hoặc webhook)
        ┌────────────────────┼────────────────────┐
        │                    │                    │
   ┌────▼─────┐         ┌────▼─────┐         ┌────▼─────┐
   │ Agent PC1 │         │ Agent PC2 │         │ Agent PCn │
   │ (service) │         │ (service) │         │ (service) │
   └───────────┘         └───────────┘         └───────────┘
        ▲                    ▲                    ▲
        │                    │                    │
        └──────── Admin trong Telegram ───────────┘
                   (chat_id whitelist)
```

- **Không có server trung gian** → đơn giản, không cần host VPS, không cần mở port trên PC (chỉ outbound HTTPS tới `api.telegram.org`).
- Mỗi agent là **một bot client** đăng ký với cùng `BOT_TOKEN` (long-polling theo nhóm `allowed_updates`, dùng `Update.message.text` chứa **tên PC** để định tuyến).
- Định tuyến bằng prefix: `/cpu pc01`, `/shot pc-ketoan-02`, hoặc lệnh `/all cpu` để fan-out tất cả.

### Vì sao không dùng webhook?
Webhook yêu cầu PC có public IP + cert. Long-polling chạy ổn sau NAT/firewall văn phòng, chỉ cần outbound 443.

---

## 3. Stack công nghệ

| Lớp                 | Lựa chọn                                                | Lý do                                          |
|---------------------|---------------------------------------------------------|------------------------------------------------|
| Ngôn ngữ            | Python 3.11                                             | Thư viện phong phú, dev nhanh                  |
| Telegram SDK        | `python-telegram-bot` v21 (asyncio)                     | API hiện đại, hỗ trợ async, ổn định            |
| System info         | `psutil`, `wmi`, `pywin32`                              | CPU/RAM/Process/Service/Power                  |
| Screenshot          | `mss` (đa monitor) + `Pillow`                           | Nhanh, không lệ thuộc PIL ImageGrab            |
| Screen recording    | `ffmpeg` (gdigrab) gọi qua subprocess                   | Encode H.264 nhẹ, file mp4 nhỏ                 |
| Webcam              | `opencv-python`                                         | Snapshot/stream từ DirectShow                  |
| Audio (mic)         | `sounddevice` + `soundfile`                             | Ghi WAV/FLAC                                   |
| Audio out / TTS     | `pyttsx3` (SAPI5) + `playsound`                         | Local, không cần Internet                      |
| Toast notification  | `win10toast-click` hoặc `winrt.windows.ui.notifications`| Pop-up Windows                                 |
| Keyboard idle       | `GetLastInputInfo` (ctypes)                             | Đo thời gian rảnh user                         |
| Clipboard           | `pyperclip` + `pywin32` (image clipboard)               | Đọc/ghi text + ảnh                             |
| File ops            | `pathlib`, `zipfile`, `shutil`                          | Built-in                                       |
| Đóng gói exe        | `PyInstaller` (--onefile --noconsole)                   | Single binary cho Inno đóng gói                |
| Installer           | **Inno Setup 6**                                        | Theo yêu cầu user                              |
| Chạy nền            | NSSM (Windows Service) hoặc Task Scheduler at-logon     | Service = chạy trước login; Task = có quyền user|
| Cấu hình            | `config.ini` mã hoá DPAPI (tuỳ chọn)                    | Bảo vệ bot token tại chỗ                       |
| Logging             | `loguru` → rotate ra `%PROGRAMDATA%\PCBot\logs`         | Debug & audit                                  |

---

## 4. Cấu trúc thư mục dự án

```
PC_BOT/
├── agent/
│   ├── main.py                  # Entry: khởi tạo Application, đăng ký handlers
│   ├── config.py                # Đọc config.ini, secrets, định danh PC
│   ├── auth.py                  # Whitelist admin chat_id + audit log
│   ├── router.py                # Định tuyến lệnh theo tên PC
│   ├── utils.py                 # Helpers (format bytes, chunk file, retry...)
│   └── handlers/
│       ├── system.py            # /cpu /ram /disk /uptime /battery /netinfo /info
│       ├── process.py           # /ps /kill /killname /startapp /services
│       ├── power.py             # /shutdown /restart /lock /sleep /logoff /cancel
│       ├── screen.py            # /shot /record /live /monitors /wallpaper
│       ├── media.py             # /webcam /micrec /tts /play /volume /mute
│       ├── files.py             # /ls /get /put /find /zip /unzip /rm
│       ├── shell.py             # /cmd /ps1 (PowerShell, có whitelist)
│       ├── activity.py          # /idle /windows /focus /usage
│       ├── network.py           # /ping /ip /wifi /speedtest
│       ├── notify.py            # /toast /msgbox /input (popup hỏi user)
│       ├── admin.py             # /pcs /whoami /update /restart_agent /loglevel
│       └── scheduler.py         # /at /cron /shutdown_at
├── installer/
│   ├── setup.iss                # Script Inno Setup chính
│   ├── post_install.ps1         # Tạo service NSSM, mở ngoại lệ Defender
│   ├── pre_uninstall.ps1        # Gỡ service, xoá log
│   └── icon.ico
├── scripts/
│   ├── build.bat                # PyInstaller → Inno → out.exe
│   ├── version.py               # Bump version
│   └── codesign.bat             # (tuỳ chọn) ký EV cert
├── assets/
│   └── nssm.exe                 # NSSM binary kèm
├── docs/
│   ├── ARCHITECTURE.md
│   ├── FEATURES.md
│   ├── COMMANDS.md
│   └── DEPLOY.md
├── requirements.txt
└── README.md
```

---

## 5. Bảo mật

1. **Whitelist `ADMIN_CHAT_IDS`** trong `config.ini`. Lệnh từ chat_id khác → bị từ chối + log.
2. **Bot token** lưu mã hoá bằng **Windows DPAPI** (`win32crypt.CryptProtectData`) — chỉ user/máy gốc giải mã được.
3. **Audit log** mọi lệnh ra `%PROGRAMDATA%\PCBot\audit.log` (append-only) — kèm chat_id, lệnh, kết quả, timestamp.
4. **Xác nhận 2 bước** cho hành động phá huỷ (`shutdown`, `rm`, `kill -F`, `wipe`): bot gửi inline button `[Xác nhận] [Huỷ]`, hết hạn sau 30s.
5. **Rate limit**: tối đa 30 lệnh/phút/admin để tránh abuse hoặc bot token bị lộ.
6. **Whitelist shell**: `/cmd` mặc định chỉ cho phép một danh sách lệnh; muốn full shell phải bật flag `unsafe_shell=true` trong config.
7. **Privacy by design**:
   - Có biểu tượng tray cho user biết agent đang chạy (mặc định **visible**, không stealth).
   - Toast pop-up khi agent ghi hình/chụp ảnh/webcam (có thể tắt theo policy).
   - File `CONSENT.txt` cài kèm + EULA hiển thị trong Inno Setup.
8. **Không lưu credentials**: agent **không** đọc password manager, browser cookie, browser history (trừ khi flag riêng + thông báo rõ).
9. **Cập nhật có chữ ký**: `/update` chỉ pull binary từ URL có hash SHA256 khớp với chuỗi ký bằng public key embed sẵn → chống MITM bot token.

---

## 6. Vòng đời lệnh (sequence)

```
Admin                  Telegram API           Agent PC01
  │   /shot pc01            │                      │
  ├────────────────────────►│                      │
  │                         │  getUpdates (poll)   │
  │                         │◄─────────────────────┤
  │                         ├─────────────────────►│ (nhận update)
  │                         │                      │ router: match "pc01"
  │                         │                      │ handlers.screen.shot()
  │                         │                      │ mss → PNG → buffer
  │                         │  sendPhoto           │
  │                         │◄─────────────────────┤
  │   📷 (ảnh)              │                      │
  │◄────────────────────────┤                      │
  │                         │                      │ audit.log("shot OK", admin)
```

---

## 7. Đóng gói & triển khai

### 7.1 Build
```bat
pip install -r requirements.txt
pyinstaller --onefile --noconsole --icon installer\icon.ico ^
    --name PCBotAgent --add-data "assets;assets" agent\main.py
ISCC.exe installer\setup.iss
```
Output: `installer\Output\PCBotAgent_Setup.exe`

### 7.2 Cài đặt
- Người dùng tải `PCBotAgent_Setup.exe` từ link nội bộ.
- Hiện EULA + nội dung CONSENT (giải thích quyền giám sát).
- Cài vào `C:\Program Files\PCBot\`.
- Tự động:
  - Tạo service `PCBotAgent` (NSSM wrap), khởi động cùng Windows.
  - Tạo registry mark cho Defender exclusion (cần admin).
  - Sinh `config.ini` với `pc_name = <hostname>` tự dò.
  - Hỏi `ADMIN_CHAT_ID` và `BOT_TOKEN` trong wizard (có thể skip nếu silent + tham số `/CHAT=... /TOKEN=...`).

### 7.3 Silent rollout cho IT
```bat
PCBotAgent_Setup.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART ^
    /CHAT=123456789 /TOKEN=xxx:yyy /PCNAME=pc-ketoan-02
```

### 7.4 Gỡ cài
- Stop service → remove → xoá `%PROGRAMDATA%\PCBot` (log, cache).
- Xuất một file `uninstall_report.txt` (số lệnh đã chạy, thời gian online) đặt ở Desktop.

---

## 8. Quan sát & vận hành

- **Heartbeat**: mỗi 5 phút agent gửi `{pc,name,uptime,version,ip}` về một channel Telegram riêng (`MONITOR_CHANNEL_ID`).
- **Offline alert**: nếu một PC mất heartbeat > 15 phút trong giờ làm việc → bot tự nhắn vào nhóm admin (`/pcs` có status).
- **Auto-update**: lệnh `/update` push tag mới — agent tự download, verify chữ ký, replace, restart.
- **Versioning**: SemVer. Hiện `/about` để xem version + commit hash.

---

## 9. Roadmap mở rộng

| Giai đoạn | Hạng mục                                                       |
|-----------|----------------------------------------------------------------|
| v1.0      | Tính năng cơ bản (mục FEATURES.md phần A)                      |
| v1.1      | Webcam, mic, TTS, toast, clipboard, file ops                   |
| v1.2      | Scheduler, idle tracker, app-usage report ngày/tuần            |
| v1.3      | Web dashboard nội bộ (Flask) song song Telegram                |
| v1.4      | Group policy: profile cấm app trong giờ làm việc (chặn game)   |
| v1.5      | Wake-on-LAN remote, Magic Packet relay                         |
| v2.0      | Multi-tenant: nhiều org dùng chung infra                       |
