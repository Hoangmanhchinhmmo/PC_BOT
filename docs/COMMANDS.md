# PC_BOT — Reference đầy đủ tất cả lệnh

Quy ước: `<pc>` = tên PC định danh (đặt khi cài) hoặc `all` để fan-out mọi PC.
Mọi lệnh chỉ nhận từ `admin_chat_ids` trong config; chat khác bị từ chối + log.

| # | Lệnh | Cú pháp | Kết quả |
|---|------|---------|---------|
| 1 | /help | /help | Danh mục lệnh có nhóm |
| 2 | /whoami | /whoami | Trả về chat_id + pc_name + role |
| 3 | /pcs | /pcs | Mỗi PC tự reply 1 dòng status |
| 4 | /info | /info \<pc\> | OS, CPU, RAM, IP, uptime, user |
| 5 | /cpu | /cpu \<pc\> | % per-core + top 5 process |
| 6 | /ram | /ram \<pc\> | RAM/Swap + top RAM consumer |
| 7 | /disk | /disk \<pc\> | Mỗi ổ used/total/% |
| 8 | /uptime | /uptime \<pc\> | d h m từ lần boot |
| 9 | /battery | /battery \<pc\> | % pin, charging, time-left |
| 10 | /who | /who \<pc\> | User Windows đang login |
| 11 | /ps | /ps \<pc\> [regex] | Top 40 process theo RAM |
| 12 | /kill | /kill \<pc\> \<pid\> | Term → kill PID |
| 13 | /killname | /killname \<pc\> \<exe\> | Đóng theo tên file |
| 14 | /startapp | /startapp \<pc\> \<alias\|path\> | Mở app từ alias hoặc path |
| 15 | /svc | /svc \<pc\> [start\|stop\|restart \<name\>] | List service / điều khiển |
| 16 | /shutdown | /shutdown \<pc\> [sec] | Tắt máy + xác nhận inline |
| 17 | /restart | /restart \<pc\> [sec] | Khởi động lại + xác nhận |
| 18 | /lock | /lock \<pc\> | Khoá màn hình |
| 19 | /sleep | /sleep \<pc\> | Ngủ |
| 20 | /hibernate | /hibernate \<pc\> | Ngủ đông |
| 21 | /logoff | /logoff \<pc\> | Đăng xuất user |
| 22 | /cancel | /cancel \<pc\> | Huỷ shutdown đang đếm |
| 23 | /shot | /shot \<pc\> [-m N\|-all\|-region x,y,w,h] | Chụp màn hình |
| 24 | /burst | /burst \<pc\> \<n\> \<interval\> | Chụp liên tiếp |
| 25 | /record | /record \<pc\> \<sec\> [-fps N] [-crf N] | Quay H.264 mp4 |
| 26 | /webcam | /webcam \<pc\> [sec] | Snapshot/quay webcam |
| 27 | /micrec | /micrec \<pc\> \<sec\> | Ghi WAV từ mic |
| 28 | /tts | /tts \<pc\> \<text\> | Đọc qua loa PC |
| 29 | /volume | /volume \<pc\> \<0-100\> | Đặt volume (cần nircmd) |
| 30 | /ls | /ls \<pc\> \<path\> | Liệt kê folder |
| 31 | /get | /get \<pc\> \<path\> | Tải file về Telegram |
| 32 | /put | reply file + caption "/put \<pc\> \<dst\>" | Upload file lên PC |
| 33 | /find | /find \<pc\> \<root\> \<glob\> | Tìm file recursive |
| 34 | /rm | /rm \<pc\> \<path\> | Xoá file/folder |
| 35 | /zip | /zip \<pc\> \<src\> \<dst.zip\> | Nén |
| 36 | /unzip | /unzip \<pc\> \<src.zip\> \<dst\> | Giải nén |
| 37 | /clipboard | /clipboard \<pc\> | Đọc clipboard hiện tại |
| 38 | /cmd | /cmd \<pc\> \<lệnh\> | Chạy cmd (whitelist) |
| 39 | /ps1 | /ps1 \<pc\> \<script\> | PowerShell (cần unsafe_shell) |
| 40 | /idle | /idle \<pc\> | Giây user không thao tác |
| 41 | /windows | /windows \<pc\> | List cửa sổ visible |
| 42 | /focus | /focus \<pc\> | App đang foreground |
| 43 | /ip | /ip \<pc\> | LAN + Public IP + ipconfig |
| 44 | /wifi | /wifi \<pc\> | netsh wlan show interfaces |
| 45 | /ping | /ping \<pc\> \<host\> | ping 4 packet |
| 46 | /trace | /trace \<pc\> \<host\> | tracert 15 hop |
| 47 | /ports | /ports \<pc\> | Listening ports + PID |
| 48 | /toast | /toast \<pc\> \<title\> :: \<body\> | Toast Win10/11 |
| 49 | /msgbox | /msgbox \<pc\> \<text\> | MessageBox block user |
| 50 | /wallpaper | /wallpaper \<pc\> \<file\|url\> | Đổi wallpaper |
| 51 | /version | /version \<pc\> | Version + Python info |
| 52 | /audit | /audit \<pc\> [N] | N dòng audit log cuối |
| 53 | /restart_agent | /restart_agent \<pc\> | Restart service NSSM |

## Hành vi đặc biệt

- **Lệnh phá huỷ** (shutdown/restart/logoff): bot trả về 2 inline button, hết hạn 30s.
- **Lệnh fan-out** (`<pc>` = `all`): mọi agent online sẽ phản hồi → chat sẽ có N reply.
- **File > 50MB**: dùng `/zip` trước rồi `/get` từng phần (Telegram giới hạn).
- **Webcam / mic**: hiển thị toast cảnh báo user (nếu `notify_user_on_capture=true`).
- **Heartbeat**: nếu có `monitor_channel_id`, mỗi 5 phút agent ping channel đó.
