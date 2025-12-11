# start_sampleapp.py
import argparse
import socket
from daemon.weaprous import WeApRous

PORT = 8000
app = WeApRous()

# KHO LƯU TRỮ ONLINE (RAM)
ACTIVE_PEERS = {}

def get_lan_ip():
    """Hàm lấy IP LAN thật của máy (VD: 192.168.1.x)"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

# --- API TASK 1 (AUTH) ---
@app.route('/login', methods=['POST'])
def login(headers, body):
    user = body.get('username')
    pw = body.get('password')
    # Hardcode login
    if (user == 'admin' and pw == 'password') or (user == 'user1' and pw == '123') or (user == 'user2' and pw == '123') or (user == 'user3' and pw == '123'):
        print(f"[Tracker] User '{user}' logged in.")
        return True 
    return False

@app.route('/logout', methods=['POST'])
def logout(headers, body):
    user = body.get('username')
    if user and user in ACTIVE_PEERS:
        del ACTIVE_PEERS[user]
        print(f"[Tracker] Removed {user} from active list.")
    return {"action": "logout"}

# --- API TASK 2 (TRACKER) ---
@app.route('/submit-info', methods=['POST'])
def submit_info(headers, body):
    user = body.get('username')
    ip = body.get('ip')
    port = body.get('port')
    
    if user and port:
        # Lưu IP thật mà Client gửi lên
        ACTIVE_PEERS[user] = {
            'ip': ip if ip else '127.0.0.1',
            'port': int(port)
        }
        print(f"[Tracker] Registered: {user} at {ip}:{port}")
        return {"status": "success"}
    return {"status": "error"}

@app.route('/get-list', methods=['GET', 'POST'])
def get_list(headers, body):
    return ACTIVE_PEERS

@app.route('/add-list', methods=['POST'])
def add_list(headers, body):
    return submit_info(headers, body)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--server-ip', default='0.0.0.0')
    parser.add_argument('--server-port', type=int, default=PORT)
    args = parser.parse_args()
    
    lan_ip = get_lan_ip()
    print(f"=======================================")
    print(f" TRACKER RUNNING ON PORT {args.server_port}")
    print(f" Local IP: http://{lan_ip}:{args.server_port}")
    print(f" LAN IP  : http://{lan_ip}:{args.server_port} <--- (Dùng cái này cho Client)")
    print(f"=======================================")
    
    app.prepare_address(args.server_ip, args.server_port)
    app.run()