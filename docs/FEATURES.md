# PC_BOT — Danh mục tính năng

> Quy ước lệnh: `/cmd <pc_name | all> [args]`
> Ví dụ: `/shot pc01`, `/kill all chrome.exe`, `/cpu pc-ketoan-02`

---

## A. NHÓM TÍNH NĂNG CƠ BẢN (theo yêu cầu)

### A1. Giám sát hệ thống
| Lệnh                      | Mô tả                                                  |
|---------------------------|--------------------------------------------------------|
| `/info <pc>`              | Tóm tắt: OS, CPU, RAM, IP, uptime, user đang login    |
| `/cpu <pc>`               | % CPU theo core + top 5 process tiêu thụ              |
| `/ram <pc>`               | RAM dùng / free / swap, top consumer                  |
| `/disk <pc>`              | Mỗi ổ: total/used/free + SMART (nếu có)               |
| `/net <pc>`               | RX/TX hiện tại + biểu đồ 60s                          |
| `/battery <pc>`           | Laptop: % pin, charging, time-left                    |
| `/temp <pc>`              | Nhiệt độ CPU/GPU (OpenHardwareMonitor)                |
| `/uptime <pc>`            | Số ngày/giờ chạy + lần boot cuối                      |
| `/who <pc>`               | User Windows hiện đang đăng nhập + RDP session        |

### A2. Quản lý tiến trình / ứng dụng
| Lệnh                                  | Mô tả                                                |
|---------------------------------------|------------------------------------------------------|
| `/ps <pc> [pattern]`                  | List process; filter theo regex                      |
| `/kill <pc> <pid>`                    | Kill 1 PID (graceful → SIGTERM → force sau 5s)       |
| `/killname <pc> <exe>`                | Đóng theo tên (vd `chrome.exe`); báo số PID đã đóng  |
| `/start <pc> <path|alias>`            | Khởi động app (alias map trong config: `excel=...`) |
| `/svc <pc>`                           | List service đang chạy                               |
| `/svc <pc> start|stop|restart <name>` | Điều khiển Windows service                           |

### A3. Power control
| Lệnh                              | Mô tả                                              |
|-----------------------------------|----------------------------------------------------|
| `/shutdown <pc> [seconds]`        | Tắt máy (mặc định 30s, có toast cảnh báo user)     |
| `/restart <pc> [seconds]`         | Khởi động lại                                      |
| `/lock <pc>`                      | Khoá màn hình (rundll32 user32.dll LockWorkStation)|
| `/sleep <pc>`                     | Ngủ                                                |
| `/hibernate <pc>`                 | Ngủ đông                                           |
| `/logoff <pc>`                    | Đăng xuất user                                     |
| `/cancel <pc>`                    | Huỷ shutdown đang đếm ngược                        |
| `/wol <pc-target>`                | Wake-on-LAN gửi magic packet đến PC khác trong LAN |

### A4. Screenshot
| Lệnh                          | Mô tả                                                  |
|-------------------------------|--------------------------------------------------------|
| `/shot <pc>`                  | Chụp toàn bộ desktop (primary monitor)                 |
| `/shot <pc> -m 2`             | Chụp monitor số 2                                      |
| `/shot <pc> -all`             | Ghép tất cả monitor thành 1 ảnh                        |
| `/shot <pc> -region 0,0,800,600` | Chụp vùng                                           |
| `/shotwin <pc> <pattern>`     | Chụp một cửa sổ theo tiêu đề (regex)                   |
| `/burst <pc> <n> <interval>`  | Chụp liên tiếp n ảnh, mỗi `interval` giây              |

### A5. Screen recording
| Lệnh                                              | Mô tả                                       |
|---------------------------------------------------|---------------------------------------------|
| `/record <pc> <duration_sec>`                     | Quay desktop H.264 mp4, gửi về Telegram     |
| `/record <pc> <duration> -fps 15 -crf 28`         | Tuỳ chỉnh chất lượng                        |
| `/live <pc> <duration>`                           | Stream JPEG/giây qua Telegram (gửi liên tục)|
| `/stopliverec <pc>`                               | Dừng phiên live đang chạy                   |

---

## B. NHÓM TÍNH NĂNG MỞ RỘNG (đề xuất)

### B1. Media & I/O ngoại vi
| Lệnh                          | Mô tả                                                    |
|-------------------------------|----------------------------------------------------------|
| `/webcam <pc>`                | Chụp 1 ảnh webcam (kèm toast cảnh báo)                   |
| `/webcam <pc> <sec>`          | Quay webcam X giây                                       |
| `/micrec <pc> <sec>`          | Ghi micro, gửi WAV                                       |
| `/tts <pc> <text>`            | Đọc text qua loa PC (cảnh báo nhân viên)                 |
| `/play <pc> <file|url>`       | Phát âm thanh trên PC (mp3/wav)                          |
| `/volume <pc> <0-100>`        | Đặt âm lượng master                                      |
| `/mute <pc>` / `/unmute <pc>` | Tắt/mở âm                                                |
| `/cd <pc> open|close`         | Mở/đóng khay CD (vui)                                    |

### B2. Files & data
| Lệnh                          | Mô tả                                                    |
|-------------------------------|----------------------------------------------------------|
| `/ls <pc> <path>`             | Liệt kê thư mục (max 200 entries, sort theo size)        |
| `/get <pc> <path>`            | Tải file PC → Telegram (chunk nếu > 50MB)                |
| `/put <pc> <path>`            | Reply 1 file vào lệnh → lưu vào path trên PC             |
| `/find <pc> <path> <pattern>` | Tìm file (recursive, glob)                               |
| `/cat <pc> <path>`            | Xem 200 dòng đầu của file text                           |
| `/rm <pc> <path>`             | Xoá file/folder (yêu cầu confirm)                        |
| `/zip <pc> <src> <dst.zip>`   | Nén                                                      |
| `/unzip <pc> <src> <dst>`     | Giải nén                                                 |
| `/diskmap <pc> <path>`        | Treemap dung lượng top folder                            |
| `/clipboard <pc>`             | Đọc clipboard hiện tại (text + image)                    |
| `/clipset <pc> <text>`        | Set clipboard                                            |

### B3. Shell & automation
| Lệnh                          | Mô tả                                                    |
|-------------------------------|----------------------------------------------------------|
| `/cmd <pc> <command>`         | Chạy cmd.exe; output trả về (timeout 30s)                |
| `/ps1 <pc> <script>`          | Chạy PowerShell (giới hạn theo whitelist)                |
| `/open <pc> <url>`            | Mở URL trong browser mặc định                            |
| `/url <pc>`                   | Lấy URL của tab Chrome/Edge active (DevTools protocol)   |
| `/keyboard <pc> <text>`       | Gõ text vào cửa sổ active (SendKeys)                     |
| `/hotkey <pc> <ctrl+alt+t>`   | Bắn tổ hợp phím                                          |
| `/click <pc> <x> <y>`         | Click chuột tại toạ độ                                   |

### B4. Hoạt động & năng suất
| Lệnh                          | Mô tả                                                    |
|-------------------------------|----------------------------------------------------------|
| `/idle <pc>`                  | Thời gian user không thao tác (phút)                     |
| `/windows <pc>`               | List cửa sổ đang mở + tiêu đề                            |
| `/focus <pc>`                 | App đang ở foreground + thời gian focus                  |
| `/usage <pc> [today|week]`    | Báo cáo thời gian dùng từng app (cần bật tracker)        |
| `/tracker <pc> on|off`        | Bật/tắt usage tracker                                    |
| `/screentime <pc>`            | Tổng thời gian màn hình hôm nay                          |

### B5. Network
| Lệnh                          | Mô tả                                                    |
|-------------------------------|----------------------------------------------------------|
| `/ip <pc>`                    | LAN IP + Public IP + Gateway + DNS                       |
| `/wifi <pc>`                  | SSID + signal + password (chỉ admin)                     |
| `/ping <pc> <host>`           | Ping 4 packet                                            |
| `/trace <pc> <host>`          | tracert                                                  |
| `/speedtest <pc>`             | Speedtest.net CLI                                        |
| `/ports <pc>`                 | Listening ports + PID                                    |
| `/arp <pc>`                   | ARP table (xem các thiết bị LAN)                         |

### B6. Notification / interaction
| Lệnh                                | Mô tả                                              |
|-------------------------------------|----------------------------------------------------|
| `/toast <pc> <title> :: <body>`     | Pop-up góc phải Windows                            |
| `/msgbox <pc> <text>`               | MessageBox khoá user, chờ OK                       |
| `/ask <pc> <question>`              | Hỏi user qua dialog Yes/No → trả lời về Telegram  |
| `/wallpaper <pc> <file|url>`        | Đổi hình nền                                       |
| `/lockscreen <pc> <text>`           | Hiện overlay full-screen với thông điệp           |

### B7. Inventory / hardware
| Lệnh                          | Mô tả                                                    |
|-------------------------------|----------------------------------------------------------|
| `/hw <pc>`                    | CPU model, RAM stick, motherboard, BIOS, GPU             |
| `/sn <pc>`                    | Serial number máy (WMIC)                                 |
| `/apps <pc>`                  | Danh sách app cài đặt (Add/Remove Programs)              |
| `/startup <pc>`               | Mục khởi động cùng Windows                               |
| `/printers <pc>`              | Máy in cài đặt                                           |
| `/usb <pc>`                   | Thiết bị USB đang cắm                                    |
| `/bt <pc>`                    | Bluetooth devices paired                                 |
| `/monitors <pc>`              | Danh sách màn hình + độ phân giải                        |
| `/drivers <pc>`               | Driver gần đây cài/update                                |
| `/winver <pc>`                | Windows version, build, edition, license status          |

### B8. Quản trị nhiều PC
| Lệnh                          | Mô tả                                                    |
|-------------------------------|----------------------------------------------------------|
| `/pcs`                        | List tất cả PC + online/offline + uptime                 |
| `/all <subcmd>`               | Fan-out lệnh đến mọi PC (vd `/all shutdown 60`)          |
| `/group <name> <pc1,pc2>`     | Tạo nhóm PC                                              |
| `/g <name> <subcmd>`          | Lệnh theo nhóm (vd `/g ketoan shutdown 60`)              |
| `/rename <pc> <newname>`      | Đổi pc_name (config + restart agent)                     |
| `/update [pc|all]`            | Tự cập nhật agent về version mới                         |
| `/restart_agent <pc>`         | Restart riêng service agent                              |
| `/loglevel <pc> debug|info`   | Đổi log level on-the-fly                                 |
| `/audit <pc> [N]`             | Xem N dòng cuối audit log                                |
| `/version <pc>`               | Build + commit hash                                      |

### B9. Lập lịch
| Lệnh                                      | Mô tả                                              |
|-------------------------------------------|----------------------------------------------------|
| `/at <pc> <HH:MM> <subcmd>`               | Chạy 1 lần vào giờ trong ngày                      |
| `/cron <pc> "<cron expr>" <subcmd>`       | Lặp theo cron (vd "0 18 * * 1-5" tắt máy CN-T6)    |
| `/jobs <pc>`                              | List lịch đang có                                  |
| `/rmjob <pc> <id>`                        | Xoá lịch                                           |
| `/quiet <pc> <HH:MM-HH:MM>`               | Giờ yên lặng (không heartbeat alert)               |

### B10. Bảo vệ & policy
| Lệnh                                          | Mô tả                                          |
|-----------------------------------------------|------------------------------------------------|
| `/block <pc> <exe>`                           | Cấm app chạy (auto-kill khi xuất hiện)         |
| `/unblock <pc> <exe>`                         | Bỏ cấm                                         |
| `/blockedlist <pc>`                           | App đang trong blacklist                       |
| `/blockurl <pc> <domain>`                     | Thêm vào hosts (chặn DNS) — cần admin          |
| `/quota <pc> <app> <minutes>`                 | Giới hạn thời gian dùng app/ngày               |
| `/defender <pc> scan|status`                  | Trigger Windows Defender                       |
| `/firewall <pc> on|off|status`                | Bật/tắt firewall (cẩn thận)                    |

### B11. Vui / tiện
| Lệnh                  | Mô tả                                                              |
|-----------------------|--------------------------------------------------------------------|
| `/joke <pc>`          | Toast một câu nói đùa cho nhân viên (lấy từ API)                  |
| `/meme <pc>`          | Đặt hình meme làm wallpaper trong 10 phút                          |
| `/spoof <pc>`         | Đảo nút chuột trái/phải 30s (chỉ chế tester nội bộ 😄)            |
| `/disco <pc>`         | Đổi wallpaper liên tục 10s/lần trong 1 phút                        |

---

## C. TÍNH NĂNG NỀN (luôn chạy không cần lệnh)

1. **Heartbeat** mỗi 5 phút về channel monitoring.
2. **Offline alert**: nếu mất > 15 phút trong giờ làm → bot báo nhóm admin.
3. **Crash recovery**: NSSM auto-restart agent nếu chết.
4. **Self-update check**: 1 lần/ngày, GET URL update server có signature.
5. **Resource guard**: nếu CPU agent > 5% liên tục 5 phút → tự throttle.
6. **Log rotation**: log file > 10MB → rotate, giữ 7 file gần nhất.
7. **Defender exclusion** (tuỳ chính sách): đăng ký exclude để không bị diệt false positive.
8. **Privacy LED tray**: icon tray đổi màu khi đang ghi hình/chụp/quay webcam.

---

## D. Lệnh đặc biệt cho admin

| Lệnh               | Mô tả                                                          |
|--------------------|----------------------------------------------------------------|
| `/help`            | Hiển thị nhóm lệnh dạng inline keyboard (paginate)             |
| `/help <cmd>`      | Hướng dẫn chi tiết 1 lệnh + ví dụ                              |
| `/menu <pc>`       | Mở menu inline button quick-action cho 1 PC                    |
| `/find_pc <kw>`    | Tìm PC theo tên/owner/IP                                       |
| `/owner <pc>`      | Xem ai đang dùng PC này (user_login + display_name)            |
| `/note <pc> <txt>` | Gắn ghi chú vào PC (vd "Máy kế toán, dùng X3")                 |
| `/export pcs.csv`  | Xuất danh sách PC + status ra CSV                              |
