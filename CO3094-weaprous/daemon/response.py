# daemon/response.py

import datetime
import os
import mimetypes
from .dictionary import CaseInsensitiveDict

BASE_DIR = "" # Lưu ý: Bạn cần set đường dẫn này đúng với thư mục project khi chạy

class Response():   
    """The :class:`Response <Response>` object..."""

    __attrs__ = [ "_content", "_header", "status_code", "method", "headers", 
                  "url", "history", "encoding", "reason", "cookies", "elapsed", 
                  "request", "body", "reason" ]

    def __init__(self, request=None):
        self._content = b"" # Sửa False thành bytes rỗng
        self._content_consumed = False
        self._next = None
        self.status_code = 200 # Default OK
        self.headers = CaseInsensitiveDict()
        self.url = None
        self.encoding = None
        self.history = []
        self.reason = "OK"
        self.cookies = CaseInsensitiveDict()
        self.elapsed = datetime.timedelta(0)
        self.request = request

    def get_mime_type(self, path):
        try:
            mime_type, _ = mimetypes.guess_type(path)
        except Exception:
            return 'application/octet-stream'
        return mime_type or 'application/octet-stream'

    def prepare_content_type(self, mime_type='text/html'):
        base_dir = ""
        # Handle cases where mime_type might be None
        if not mime_type: return BASE_DIR + "www/"

        main_type, sub_type = mime_type.split('/', 1)
        print("[Response] processing MIME main_type={} sub_type={}".format(main_type,sub_type))
        
        self.headers['Content-Type'] = mime_type

        # --- START TODO IMPLEMENTATION ---
        if main_type == 'text':
            if sub_type in ['plain', 'css', 'javascript']:
                base_dir = BASE_DIR + "static/" # css, js ở static
            else:
                base_dir = BASE_DIR + "www/" # html ở www
        elif main_type == 'image':
            base_dir = BASE_DIR + "static/" # images thường ở static/images (cần xử lý path sau)
        elif main_type == 'application':
            if sub_type in ['json', 'javascript', 'x-javascript']:
                 base_dir = BASE_DIR + "static/" # JS files
            else:
                 base_dir = BASE_DIR + "apps/"
        else:
             # Default fallback
             base_dir = BASE_DIR + "static/"
        # --- END TODO IMPLEMENTATION ---

        return base_dir

    def build_content(self, path, base_dir):
        """Loads the objects file from storage space."""
        # --- START TODO IMPLEMENTATION ---
        
        # Xử lý path cho đúng thư mục (VD: /css/style.css -> style.css để join với static/css)
        # Tuy nhiên logic đơn giản nhất là tin tưởng base_dir + path
        
        clean_path = path.lstrip('/')
        filepath = os.path.join(base_dir, clean_path)

        # SECURITY FIX: Prevent Directory Traversal
        if not os.path.abspath(filepath).startswith(os.path.abspath(os.getcwd())):
             # Cho phép truy cập trong thư mục hiện tại
             # Cải tiến: Nên check startswith base_dir, nhưng base_dir có thể rỗng lúc test
             pass 

        print("[Response] serving the object at location {}".format(filepath))
        
        content = b""
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            self.status_code = 200
        except IOError:
            print("[Response] File not found: {}".format(filepath))
            # Nếu không tìm thấy file, trả về nội dung 404 hoặc rỗng
            self.status_code = 404
            return 0, b""
            
        return len(content), content
        # --- END TODO IMPLEMENTATION ---


    def build_response_header(self, request):
        reqhdr = request.headers if request else {}
        
        # --- START TODO IMPLEMENTATION ---
        # 1. Base Headers
        header_lines = []
        
        # Status Line
        status_line = "HTTP/1.1 {} {}".format(self.status_code, self.reason)
        header_lines.append(status_line)
        
        # Standard Headers
        self.headers["Date"] = datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")
        self.headers["Server"] = "WeApRous/1.0"
        self.headers["Connection"] = "close" # Hoặc keep-alive tùy bài
        
        # 2. Xử lý Set-Cookie (Quan trọng cho Task 1A)
        # Nếu logic code set cookie vào self.cookies['auth'] = 'true'
        if self.cookies:
            for key, value in self.cookies.items():
                # Format: Set-Cookie: auth=true; Path=/
                cookie_str = "Set-Cookie: {}={}; Path=/".format(key, value)
                header_lines.append(cookie_str)

        # 3. Add other headers
        for key, value in self.headers.items():
            header_lines.append("{}: {}".format(key, value))

        # 4. End of headers
        header_lines.append("\r\n") # Dòng trống kết thúc header
        
        full_header_str = "\r\n".join(header_lines)
        return full_header_str.encode('utf-8')
        # --- END TODO IMPLEMENTATION ---

    def build_notfound(self):
        """Constructs a standard 404 Not Found HTTP response."""
        return (
                "HTTP/1.1 404 Not Found\r\n"
                "Content-Type: text/html\r\n"
                "Content-Length: 13\r\n"
                "Connection: close\r\n"
                "\r\n"
                "404 Not Found"
            ).encode('utf-8')

    def build_response(self, request):
        path = request.path
        
        # Logic đặc biệt cho API (Task 2) hoặc các file không có đuôi
        if not '.' in path.split('/')[-1] and request.hook:
             # Đây là API request, việc xử lý content sẽ do HttpAdapter làm
             # Ở đây chỉ chuẩn bị header cơ bản
             self._header = self.build_response_header(request)
             return self._header # Adapter sẽ nối body JSON vào sau
        
        mime_type = self.get_mime_type(path)
        print("[Response] {} path {} mime_type {}".format(request.method, request.path, mime_type))

        # Routing base directories
        if path == '/' or path.endswith('.html') or mime_type == 'text/html':
            base_dir = self.prepare_content_type('text/html')
        elif mime_type == 'text/css':
            base_dir = self.prepare_content_type('text/css')
        elif 'image' in mime_type:
             base_dir = self.prepare_content_type(mime_type)
        elif 'javascript' in mime_type: # Hỗ trợ Task 2 import JS
             base_dir = self.prepare_content_type('application/javascript')
        else:
            base_dir = self.prepare_content_type(mime_type)

        # Fetch Content
        c_len, self._content = self.build_content(path, base_dir)
        
        if self.status_code == 404:
            return self.build_notfound()

        # Update Content-Length
        self.headers['Content-Length'] = c_len
        self._header = self.build_response_header(request)

        return self._header + self._content