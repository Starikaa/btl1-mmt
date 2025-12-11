# start_peer.py
import argparse
import threading
import json
import socket
import urllib.request
import urllib.parse
from daemon.weaprous import WeApRous

# --- CẤU HÌNH ---
# Mặc định Tracker ở localhost, nhưng có thể ghi đè bằng args

MY_USERNAME = "unknown"
MY_PORT = 9000

app = WeApRous()
INBOX = []

def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"
    
MY_IP = get_lan_ip()
TRACKER_URL = f"http://{MY_IP}:8000"

# --- HTTP UTILS ---
def http_post(url, data_dict):
    try:
        json_data = json.dumps(data_dict).encode('utf-8')
        req = urllib.request.Request(url, data=json_data, method='POST')
        req.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"[HTTP Error] POST {url}: {e}")
        return None

def http_get(url):
    try:
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"[HTTP Error] GET {url}: {e}")
        return {}

def http_login_form(url, username, password):
    try:
        data = urllib.parse.urlencode({'username': username, 'password': password}).encode()
        req = urllib.request.Request(url, data=data, method='POST')
        with urllib.request.urlopen(req) as response:
            return response.status, response.headers.get('Set-Cookie', '')
    except Exception as e:
        print(f"[Login Error] {e}")
        return 500, ""

# --- API NHẬN TIN (P2P ENDPOINT) ---
@app.route('/p2p/receive', methods=['POST'])
def p2p_receive(headers, body):
    sender = body.get('sender')
    msg = body.get('message')
    if sender and msg:
        print(f"\n[Tin nhắn mới] Từ {sender}: {msg}")
        INBOX.append({'sender': sender, 'msg': msg})
        return {"status": "received"}
    return {"status": "error"}

# --- 6 API CẦU NỐI CHO WEB (LOCAL BRIDGE) ---

# 1. LOCAL LOGIN (Login + Báo danh IP thật)
@app.route('/local-login', methods=['POST'])
def local_login(headers, body):
    user = body.get('username')
    pw = body.get('password')
    
    # Bước 1: Login lên Tracker
    status, cookie = http_login_form(f"{TRACKER_URL}/login", user, pw)
    if status != 200 and 'auth=true' not in cookie:
         return {"status": "fail", "message": "Sai mật khẩu hoặc Tracker lỗi"}

    # Bước 2: Lấy IP LAN thật của máy này
    real_ip = get_lan_ip()
    
    # Bước 3: Báo danh lên Tracker
    info_data = {'username': user, 'ip': real_ip, 'port': MY_PORT}
    http_post(f"{TRACKER_URL}/submit-info", info_data)
    
    global MY_USERNAME, MY_IP
    MY_USERNAME = user
    MY_IP = real_ip
    
    return {"status": "success", "user": user, "ip": real_ip}

# 2. LOCAL LOGOUT
@app.route('/local-logout', methods=['POST'])
def local_logout(headers, body):
    global MY_USERNAME
    
    # Báo Tracker xóa tên
    http_post(f"{TRACKER_URL}/logout", {'username': MY_USERNAME})  
    MY_USERNAME = "unknown"
    
    resp_body = json.dumps({"action": "logout"})
    resp_headers = {
        'Content-Type': 'application/json',
        'Set-Cookie': 'peer_session=; Path=/; Max-Age=0' # Xóa cookie
    }
    return resp_body, 200, resp_headers

# 3. LOCAL GET LIST (Proxy lấy danh sách bạn bè)
@app.route('/local-get-list', methods=['GET'])
def local_get_list(headers, body):
    # Lấy list từ Tracker về cho Web hiển thị
    return http_get(f"{TRACKER_URL}/get-list")

# 4. LOCAL MY INFO (Cho Web hiển thị status)
@app.route('/local-my-info', methods=['GET'])
def local_my_info(headers, body):
    # --- Đọc user từ Cookie ---
    cookie_header = headers.get('Cookie', '') or headers.get('cookie', '')
    
    # Tìm xem có 'peer_session=...' trong cookie không
    detected_user = "unknown"
    if 'peer_session=' in cookie_header:
        try:
            # Tách chuỗi cookie để lấy username
            # VD: "auth=true; peer_session=user1; other=..."
            items = cookie_header.split(';')
            for item in items:
                if 'peer_session=' in item:
                    detected_user = item.split('peer_session=')[1].strip()
                    break
        except:
            detected_user = "unknown"
            
    # Đồng bộ lại biến toàn cục (đề phòng server bị restart mất biến RAM)
    global MY_USERNAME
    if detected_user != "unknown":
        MY_USERNAME = detected_user

    return {
        "username": detected_user, # Trả về user đọc được từ Cookie
        "ip": MY_IP,
        "port": MY_PORT,
        "tracker": TRACKER_URL
    }
    
@app.route('/local-connect', methods=['POST'])
def local_connect(headers, body):
    target_username = body.get('target_user')
    
    print(f"[P2P] Connecting to {target_username}...")
    
    # Bước 1: Hỏi Tracker xem người đó đang ở đâu
    try:
        # Giả sử tracker có API trả về list, ta lấy về lọc lại (hoặc gọi API lookup nếu có)
        # Ở đây ta dùng lại /get-list cho tiện
        list_res = http_get(f"{TRACKER_URL}/get-list")
        
        if target_username not in list_res:
            return {"status": "fail", "message": "User offline or not found"}
            
        target_info = list_res[target_username]
        target_ip = target_info['ip']
        target_port = target_info['port']
        
        # Bước 2: Gửi lời chào (Handshake) trực tiếp tới Peer đó
        # Đây chính là hành động "Connect" theo yêu cầu đề bài
        handshake_url = f"http://{target_ip}:{target_port}/p2p/handshake"
        
        # Gửi kèm tên mình để họ biết ai đang gọi
        payload = {'sender': MY_USERNAME}
        
        # Gọi sang máy bạn kia
        resp = http_post(handshake_url, payload)
        
        # Nếu máy kia trả lời OK
        if resp and resp.get('status') == 'connected':
            return {"status": "success", "message": f"Connected to {target_username}"}
        else:
            return {"status": "fail", "message": "Peer refused connection"}

    except Exception as e:
        print(f"Error connecting: {e}")
        return {"status": "error", "message": str(e)}


# API P2P: Nhận lời chào từ người khác
@app.route('/p2p/handshake', methods=['POST'])
def p2p_handshake(headers, body):
    sender = body.get('sender')
    print(f"--- [Notification] {sender} has connected to chat! ---")
    
    # Ở đây bạn có thể lưu sender vào một danh sách "Active Friends" nếu muốn
    # Nhưng đơn giản nhất là trả về OK để xác nhận "Tôi đang Online"
    
    return {"status": "connected", "message": "Welcome!"}

# 5. SEND PEER (Gửi tin nhắn)
@app.route('/send-peer', methods=['POST'])
def send_peer(headers, body):
    receiver = body.get('to')
    msg = body.get('message')
    
    # Lấy IP bạn bè từ Tracker
    tracker_res = http_get(f"{TRACKER_URL}/get-list")
    
    if tracker_res and receiver in tracker_res:
        target = tracker_res[receiver]
        # Gửi HTTP P2P sang IP thật của bạn bè
        target_url = f"http://{target['ip']}:{target['port']}/p2p/receive"
        
        payload = {'sender': MY_USERNAME, 'message': msg}
        res = http_post(target_url, payload)
        
        if res:
            return {"status": "sent"}
    
    return {"status": "error", "message": "User offline"}

@app.route('/broadcast-peer', methods=['POST'])
def broadcast_peer(headers, body):
    msg = body.get('message')
    
    # 1. Lấy danh sách tất cả Peer từ Tracker
    tracker_res = http_get(f"{TRACKER_URL}/get-list")
    
    if not tracker_res:
        return {"status": "error", "message": "Không lấy được danh sách Peer"}

    count = 0
    # 2. Duyệt qua từng người và gửi tin
    for user, info in tracker_res.items():
        # Không gửi cho chính mình
        if user != MY_USERNAME:
            try:
                # URL nhận tin của Peer kia
                target_url = f"http://{info['ip']}:{info['port']}/p2p/receive"
                
                # Thêm tiền tố [BROADCAST] để người nhận dễ phân biệt
                payload = {'sender': MY_USERNAME, 'message': f"[BROADCAST] {msg}"}
                
                # Gửi HTTP POST
                http_post(target_url, payload)
                count += 1
                print(f"[Broadcast] Sent to {user}")
            except:
                print(f"[Broadcast] Failed to send to {user}")

    return {"status": "success", "sent_count": count}

# 6. CHECK INBOX (Web polling)
@app.route('/check-inbox', methods=['GET'])
def check_inbox(headers, body):
    if INBOX:
        data = list(INBOX)
        INBOX.clear()
        return {"messages": data}
    return {"messages": []}

# --- MAIN ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    # Các tham số chạy (Mặc định Tracker ở localhost, nếu khác máy phải nhập --tracker-ip)
    parser.add_argument('--tracker-ip', default=MY_IP, help='IP của máy chạy Tracker')
    parser.add_argument('--tracker-port', type=int, default=9000, help='Port của Tracker')
    parser.add_argument('--server-ip', default='0.0.0.0')
    parser.add_argument('--server-port', type=int, default=9000)
    args = parser.parse_args()
    
    MY_PORT = args.server_port
    TRACKER_URL = f"http://{args.tracker_ip}:{args.tracker_port}"
    if args.server_ip != '0.0.0.0' and args.server_ip != '127.0.0.1' and args.server_ip != 'localhost':
        MY_IP = args.server_ip
    else:
        MY_IP = get_lan_ip() # Tự động dò nếu không nhập IP cụ thể
    
    print(f"==========================================")
    print(f" PEER STARTED ON PORT: {MY_PORT}")
    print(f" MY LAN IP: {MY_IP}")
    print(f" CONNECTING TO TRACKER: {TRACKER_URL}")
    print(f" -> Web Interface: http://localhost:{MY_PORT}")
    print(f"==========================================")
    
    app.prepare_address(args.server_ip, args.server_port)
    app.run()