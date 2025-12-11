Để thuận tiện demo, cần cấu hình ip trong hosts file Windows bằng cách
-	Mở notepad mới bằng chế độ administrator
-	Thêm dòng sau vào dưới cùng của file.
<IP máy>       app1.local
<IP máy>       app2.local

Các bước chạy chương trình
- Terminal 1: python start_sampleapp.py --server-ip <IP máy> --server-port 8000 (Tracker)
- Terminal 2: python start_proxy.py --server-ip <IP máy> --server-port 8080 (Proxy)
- Terminal 3: python start_peer.py --server-ip <IP máy> --server-port 9001 (user1)
- Terminal 4: python start_peer.py --server-ip <IP máy> --server-port 9002 (user2)
- Terminal 5: python start_peer.py --server-ip <IP máy> --server-port 9003 (user3)

Bật 3 browser khác nhau hoàn toàn. 1 Google, 1 Google ẩn danh, 1 Browser khác Google
Lần lượt đăng nhập vào Browser thứ 1: app1.local:8080, Browser thứ 2 và 3: app2.local:8080

Đăng nhập: user1 - 123, user2 - 123, user3 - 123