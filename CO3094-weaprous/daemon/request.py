from .dictionary import CaseInsensitiveDict
import json

class Request():
    # ... (Giữ nguyên phần __attrs__ và __init__) ...
    __attrs__ = [ "method", "url", "headers", "body", "reason", "cookies", "body", "routes", "hook" ]

    def __init__(self):
        self.method = None
        self.url = None
        self.headers = None
        self.path = None        
        self.cookies = {} 
        self.body = None
        self.routes = {}
        self.hook = None
        self.auth = {} 

    def extract_request_line(self, request):
        try:
            lines = request.splitlines()
            if not lines: return None, None, None
            first_line = lines[0]
            parts = first_line.split()
            if len(parts) < 3: return None, None, None
            
            method, path, version = parts[0], parts[1], parts[2]
            if path == '/': path = '/index.html'
            return method, path, version
        except Exception:
            return None, None, None

    def prepare_headers(self, header_str):
        """Prepares the given HTTP headers."""
        # FIX: Chỉ xử lý chuỗi header, không xử lý toàn bộ request
        lines = header_str.split('\r\n')
        headers = CaseInsensitiveDict()
        # Bỏ dòng đầu tiên (Request Line)
        for line in lines[1:]:
            if ': ' in line:
                key, val = line.split(': ', 1)
                headers[key] = val
        return headers

    def prepare(self, request, routes=None):
        """Prepares the entire request with the given parameters."""
        
        # >>> FIX QUAN TRỌNG: Tách Header và Body dựa vào dòng trống (\r\n\r\n) <<<
        if '\r\n\r\n' in request:
            header_part, body_part = request.split('\r\n\r\n', 1)
        else:
            header_part = request
            body_part = ''

        # 1. Parse Request Line & Headers (Chỉ dùng phần header_part)
        self.method, self.path, self.version = self.extract_request_line(header_part)
        print("[Request] {} path {} version {}".format(self.method, self.path, self.version))

        self.headers = self.prepare_headers(header_part)

        # 2. Parse Cookies
        cookie_header = self.headers.get('cookie', '')
        if cookie_header:
            cookie_list = cookie_header.split(';')
            for item in cookie_list:
                if '=' in item:
                    key, val = item.strip().split('=', 1)
                    self.cookies[key] = val
        
        # 3. Parse Body (Gọi hàm xử lý body với phần body_part đã tách)
        self.prepare_body(body_part)

        # 4. WebApp Hook (Routing) - Để cuối cùng để hook nhận được body đã parse
        if routes and routes != {}:
            self.routes = routes
            route_key = (self.method, self.path)
            self.hook = routes.get(route_key)
            if self.hook:
                print("[Request] Hook found for route: {}".format(route_key))

        return

    def prepare_body(self, data, files=None, json_data=None):
        self.body = data
        self.prepare_content_length(self.body)
        self.auth = {} # Reset auth

        # Logic nhận diện Form Data hoặc JSON
        if self.body:
            # Case 1: JSON (Cho Chat App)
            if self.body.startswith('{') and self.body.endswith('}'):
                try:
                    self.auth = json.loads(self.body)
                    print("[Request] Body parsed as JSON: {}".format(self.auth))
                except:
                    pass
            
            # Case 2: Form Data (Cho Login: username=admin&password=...)
            # Chỉ parse nếu chưa có auth (tức là không phải JSON)
            if not self.auth and ('=' in self.body):
                try:
                    # Parse username=admin&password=123
                    pairs = self.body.split('&')
                    for pair in pairs:
                        if '=' in pair:
                            key, val = pair.split('=', 1)
                            # Cần decode URL nếu có ký tự đặc biệt, nhưng bài tập cơ bản thì trim là đủ
                            self.auth[key.strip()] = val.strip()
                    print("[Request] Body parsed as Form Data: {}".format(self.auth))
                except Exception as e:
                    print("[Request] Failed to parse body: {}".format(e))
        return

    def prepare_content_length(self, body):
        if body:
            self.headers["Content-Length"] = str(len(body))
        else:
            self.headers["Content-Length"] = "0"
        return

    def prepare_auth(self, auth, url=""):
        pass

    def prepare_cookies(self, cookies):
        pass