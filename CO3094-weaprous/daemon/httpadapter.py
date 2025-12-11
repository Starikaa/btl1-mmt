# daemon/httpadapter.py

import socket
import json
from .request import Request
from .response import Response
from .dictionary import CaseInsensitiveDict

class HttpAdapter:
    """
    A mutable :class:`HTTP adapter <HTTP adapter>` for managing client connections
    and routing requests.
    """

    __attrs__ = [
        "ip",
        "port",
        "conn",
        "connaddr",
        "routes",
        "request",
        "response",
    ]

    def __init__(self, ip, port, conn, connaddr, routes):
        #: IP address.
        self.ip = ip
        #: Port.
        self.port = port
        #: Connection
        self.conn = conn
        #: Conndection address
        self.connaddr = connaddr
        #: Routes
        self.routes = routes
        #: Request
        self.request = Request()
        #: Response
        self.response = Response()

    def handle_client(self, conn, addr, routes):
        """
        Handle an incoming client connection.
        Modified to support Auth (Task 1) and Chat API (Task 2).
        """
        self.conn = conn        
        self.connaddr = addr
        req = self.request
        resp = self.response

        # 1. Tránh treo Thread: Set timeout (Task 2 rất cần cái này khi Peer bị lag)
        conn.settimeout(5.0)

        try:
            # 2. Đọc dữ liệu: Tăng buffer lên để nhận đủ JSON body
            msg = conn.recv(4096).decode('utf-8', errors='ignore')
            if not msg:
                conn.close()
                return

            # 3. Phân tích Request
            req.prepare(msg, routes)

            # --- LOGIC TASK 1B: ACCESS CONTROL ---
            # Nếu truy cập trang chủ mà chưa có cookie auth=true
            if req.path == '/' or req.path == '/index.html':
                auth_cookie = req.cookies.get('auth')
                if auth_cookie != 'true':
                    print("[HttpAdapter] Access Denied. Redirecting to 401/Login.")
                    # Buộc chuyển hướng phục vụ trang 401 hoặc Login
                    req.path = '/401.html' # Đảm bảo bạn có file này trong thư mục www
                    resp.status_code = 401
                else:
                    print("[HttpAdapter] Access Granted to Index.")
                    req.path = '/index.html'
                    resp.status_code = 200
            
            # --- LOGIC TASK 1A & TASK 2: XỬ LÝ HOOK (ROUTING) ---
            if req.hook:
                print("[HttpAdapter] Processing Hook: {} {}".format(req.method, req.path))
                
                # Gọi hàm xử lý (được định nghĩa trong start_sampleapp.py)
                # Truyền headers và auth (body đã parse)
                # result là giá trị return của hàm (ví dụ: dict, hoặc True/False)
                result = req.hook(headers=req.headers, body=req.auth)

                # >>> TASK 1A: XỬ LÝ LOGIN ĐẶC BIỆT <<<
                if req.path == '/login' and req.method == 'POST':
                    # Quy ước: Nếu hàm login trả về True hoặc dict không rỗng -> Thành công
                    if result:
                        print("[HttpAdapter] Login Success. Setting Cookie.")
                        resp.cookies['auth'] = 'true'
                        # Sau khi login thành công, phục vụ ngay trang Index
                        req.path = '/index.html'
                        # Xóa hook để nó rơi xuống phần phục vụ file static bên dưới
                        req.hook = None 
                    else:
                        print("[HttpAdapter] Login Failed.")
                        req.path = '/401.html'
                        resp.status_code = 401
                        req.hook = None
                        
                elif isinstance(result, dict) and result.get('action') == 'logout':
                    print("[HttpAdapter] Executing Logout...")
                    
                    # Set giá trị thành 'false' để vô hiệu hóa ngay lập tức
                    # Max-Age=0 báo trình duyệt xóa cookie này ngay
                    resp.cookies['auth'] = 'false; Max-Age=0'
                    
                    # Chuyển hướng người dùng về trang login.html
                    req.path = '/login.html'
                    resp.status_code = 200 
                    
                    # Xóa hook để Adapter không trả về JSON, mà nhảy xuống dưới để đọc file login.html
                    req.hook = None

                # >>> TASK 2: XỬ LÝ API CHAT (JSON RESPONSE) <<<
                # Nếu hook trả về dữ liệu (dict) và không phải login redirect
                elif result is not None:
                    # Chuyển dict thành JSON string
                    json_response = json.dumps(result)
                    
                    # Tự xây dựng response JSON trả về ngay lập tức
                    resp.headers['Content-Type'] = 'application/json'
                    resp.status_code = 200
                    
                    # Build header
                    header_bytes = resp.build_response_header(req)
                    
                    # Send Header + Body
                    conn.sendall(header_bytes + json_response.encode('utf-8'))
                    conn.close()
                    return

            # 4. Phục vụ Static Files (HTML, CSS, JS)
            # (Chạy vào đây nếu không có hook, hoặc sau khi Login thành công)
            response_bytes = resp.build_response(req)
            conn.sendall(response_bytes)

        except socket.timeout:
            print("[HttpAdapter] Connection timed out")
        except Exception as e:
            print("[HttpAdapter] Error: {}".format(e))
        finally:
            conn.close()

    def add_headers(self, request):
        pass

    def build_proxy_headers(self, proxy):
        headers = {}
        username, password = ("user1", "password")
        if username:
            # Basic dummy auth
            import base64
            # headers["Proxy-Authorization"] = "Basic " + base64.b64encode(f"{username}:{password}".encode()).decode()
            pass
        return headers