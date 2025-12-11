#
# Copyright (C) 2025 pdnguyen of HCMC University of Technology VNU-HCM.
# All rights reserved.
# This file is part of the CO3093/CO3094 course,
# and is released under the "MIT License Agreement". Please see the LICENSE
# file that should have been included as part of this package.
#
# WeApRous release
#
# The authors hereby grant to Licensee personal permission to use
# and modify the Licensed Source Code for the sole purpose of studying
# while attending the course
#


"""
start_backend
~~~~~~~~~~~~~~~~~

This module provides a simple entry point for deploying backend server process
using the socket framework. It parses command-line arguments to configure the
server's IP address and port, and then launches the backend server.
"""

import socket
import argparse

from daemon import create_backend

# Default port number used if none is specified via command-line arguments.
PORT = 9000 

HTML_INDEX = """
<!DOCTYPE html>
<html>
<head><title>Task 1 Dashboard</title></head>
<body style="text-align:center; padding-top:50px; font-family:sans-serif;">
    <h1 style="color:green">Welcome to Task 1 Server!</h1>
    <p>You are authenticated via Cookie.</p>
    <div style="padding:20px; background:#e8f5e9; display:inline-block; border-radius:10px;">
        <p><b>Cookie Status:</b> Valid (auth=true)</p>
    </div>
    <br><br>
    <form action="/logout" method="POST">
        <input type="submit" value="Logout" style="padding:10px 20px; cursor:pointer;">
    </form>
</body>
</html>
"""

# 2. Trang 401 Unauthorized (Khi chưa đăng nhập)
HTML_401 = """
<!DOCTYPE html>
<html>
<head><title>401 Unauthorized</title></head>
<body style="text-align:center; padding-top:50px; font-family:sans-serif;">
    <h1 style="color:red">401 Unauthorized</h1>
    <p>Access is denied. You must log in to view this content.</p>
    <hr style="width:50%">
    <p>Please <a href="/task1-login" style="font-weight:bold; font-size:1.2em;">Click Here to Login</a></p>
</body>
</html>
"""

# 3. Trang Login Form (Dành riêng cho Task 1 - Form POST chuẩn)
HTML_LOGIN_FORM = """
<!DOCTYPE html>
<html>
<head><title>Server Login</title></head>
<body style="text-align:center; padding-top:50px; font-family:sans-serif;">
    <h2>Server Authentication</h2>
    <div style="border:1px solid #ccc; padding:20px; display:inline-block; border-radius:10px;">
        <form action="/login" method="POST">
            <div style="margin-bottom:10px;">
                <input type="text" name="username" placeholder="Username (admin)" required style="padding:8px;">
            </div>
            <div style="margin-bottom:10px;">
                <input type="password" name="password" placeholder="Password (password)" required style="padding:8px;">
            </div>
            <input type="submit" value="Login" style="padding:8px 20px; background:#007bff; color:white; border:none; cursor:pointer;">
        </form>
    </div>
    <p><a href="/">Back to Home</a></p>
</body>
</html>
"""

# --- CÁC HÀM XỬ LÝ (HANDLERS) ---

def handle_index(headers, body):
    """Xử lý khi vào trang chủ / (Task 1B)"""
    # Lấy cookie
    cookie_header = headers.get('Cookie', '') or headers.get('cookie', '')
    
    # Kiểm tra cookie
    if 'auth=true' in cookie_header:
        print("[Backend] Cookie Valid -> Serving Index")
        return HTML_INDEX, 200, {'Content-Type': 'text/html'}
    else:
        print("[Backend] Cookie Missing -> Serving 401")
        return HTML_401, 401, {'Content-Type': 'text/html'}

def handle_show_login_form(headers, body):
    """Hiển thị form đăng nhập (GET)"""
    return HTML_LOGIN_FORM, 200, {'Content-Type': 'text/html'}

def handle_do_login(headers, body):
    """Xử lý gửi form đăng nhập (POST) (Task 1A)"""
    user = body.get('username')
    pw = body.get('password')
    
    print(f"[Backend] Processing Login: {user}")

    if (user == 'admin' and pw == 'password') or (user == 'user1' and pw == '123'):
        # Đăng nhập đúng -> Set Cookie -> Redirect về trang chủ /
        # (Dùng meta refresh để redirect cho chắc ăn nếu browser không hỗ trợ header Location)
        success_html = """
        <html><head><meta http-equiv="refresh" content="0;url=/" /></head>
        <body>Redirecting...</body></html>
        """
        return success_html, 200, {
            'Content-Type': 'text/html',
            'Set-Cookie': 'auth=true; Path=/' # <--- KEY POINT: Set Cookie
        }
    else:
        # Đăng nhập sai -> Về lại 401
        return HTML_401, 401, {'Content-Type': 'text/html'}

def handle_logout(headers, body):
    """Xử lý đăng xuất"""
    # Xóa cookie (Max-Age=0) -> Redirect về /
    logout_html = """
    <html><head><meta http-equiv="refresh" content="0;url=/" /></head>
    <body>Logging out...</body></html>
    """
    return logout_html, 200, {
        'Content-Type': 'text/html',
        'Set-Cookie': 'auth=true; Path=/; Max-Age=0'
    }

# ---------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog='Backend')
    parser.add_argument('--server-ip', type=str, default='0.0.0.0')
    parser.add_argument('--server-port', type=int, default=PORT)
    args = parser.parse_args()
    
    # Định nghĩa các tuyến đường (Routes)
    my_routes = {
        '/': handle_index,              # Trang chủ (Check Cookie)
        '/task1-login': handle_show_login_form, # Trang hiện Form Login (Mới)
        '/login': handle_do_login,      # Xử lý POST login
        '/logout': handle_logout        # Xử lý Logout
    }

    print(f"--- SERVER TASK 1 RUNNING ON PORT {args.server_port} ---")
    create_backend(args.server_ip, args.server_port, my_routes)
