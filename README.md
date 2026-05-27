# PC_BOT — Telegram Agent quản trị PC nội bộ

Hệ thống agent cài lên PC văn phòng (có sự đồng ý của người dùng), điều khiển toàn bộ qua **một bot Telegram duy nhất**: giám sát, đóng app, tắt máy, chụp/quay màn hình, webcam, mic, file ops, lập lịch… và nhiều tính năng mở rộng khác.

> ⚠️ **Chỉ triển khai trên máy thuộc tổ chức của bạn, có CONSENT của user.**
> File `installer/CONSENT.txt` được hiển thị bắt buộc khi cài đặt.

## Tài liệu
- [Kiến trúc](docs/ARCHITECTURE.md) — sơ đồ topology, stack, bảo mật.
- [Danh mục tính năng](docs/FEATURES.md) — 70+ lệnh chia 11 nhóm.
- [Hướng dẫn triển khai](docs/DEPLOY.md) — build, cài đơn lẻ, silent rollout.

## Cấu trúc

```
agent/         # Python source, đóng gói bằng PyInstaller
installer/     # Inno Setup script + PS1 post/pre install
scripts/       # build.bat
assets/        # nssm.exe, ffmpeg.exe (tự bổ sung)
docs/          # Tài liệu .md
```

## Quick start

```bat
REM 1) cài Python 3.11 + Inno Setup 6
REM 2) bỏ nssm.exe + ffmpeg.exe vào assets/
REM 3) build
scripts\build.bat
REM 4) installer\Output\PCBotAgent_Setup_*.exe — cài lên các PC
```

Trên Telegram, sau khi bot online:

```
/help                   → danh mục lệnh
/pcs                    → liệt kê tất cả PC online
/info pc01              → thông tin máy pc01
/shot pc-ketoan-02      → chụp màn hình
/record pc01 10         → quay 10 giây
/shutdown all 60        → tắt mọi máy sau 60s (cần xác nhận)
```

## Tính năng nổi bật (tóm tắt)

- **Monitoring**: CPU/RAM/Disk/Net/Battery/Uptime/User
- **Process**: list/kill/start/svc
- **Power**: shutdown/restart/lock/sleep/hibernate/logoff/cancel + xác nhận 2 bước
- **Capture**: screenshot đa monitor, vùng, quay H.264 mp4, burst, live
- **Media**: webcam, mic, TTS, đổi volume, wallpaper, toast/msgbox
- **Files**: ls/get/put/find/rm/zip/unzip + clipboard
- **Shell**: cmd whitelist + ps1 (yêu cầu flag unsafe)
- **Activity**: idle time, list windows, focus app
- **Network**: ip/wifi/ping/trace/ports
- **Admin**: pcs/version/audit/restart_agent + heartbeat tự động

## Bảo mật
- Whitelist `admin_chat_ids` — chat ngoài bị từ chối + log.
- Audit log `C:\ProgramData\PCBot\audit.log`.
- Xác nhận inline button cho lệnh phá huỷ.
- Rate limit 30 lệnh/phút.
- CONSENT.txt + EULA bắt buộc đọc khi cài.
- Service chạy auto-restart qua NSSM.

## Mở rộng
Xem [FEATURES.md mục B](docs/FEATURES.md) cho 50+ tính năng mở rộng (scheduler, block app, quota, WoL, inventory hardware, USB list, v.v.).
