#
# Copyright (C) 2025 pdnguyen of HCMC University of Technology VNU-HCM.
# All rights reserved.
# This file is part of the CO3093/CO3094 course.
#
# WeApRous release
#
# The authors hereby grant to Licensee personal permission to use
# and modify the Licensed Source Code for the sole purpose of studying
# while attending the course
#

"""
daemon.proxy
~~~~~~~~~~~~~~~~~

This module implements a simple proxy server using Python's socket and threading libraries.
It routes incoming HTTP requests to backend services based on hostname mappings and returns
the corresponding responses to clients.

Requirement:
-----------------
- socket: provides socket networking interface.
- threading: enables concurrent client handling via threads.
- response: customized :class: `Response <Response>` utilities.
- httpadapter: :class: `HttpAdapter <HttpAdapter >` adapter for HTTP request processing.
- dictionary: :class: `CaseInsensitiveDict <CaseInsensitiveDict>` for managing headers and cookies.
"""
import socket
import threading
from .response import *
from .httpadapter import HttpAdapter
from .dictionary import CaseInsensitiveDict

#: A dictionary mapping hostnames to backend IP and port tuples.
PROXY_PASS = {
    "192.168.56.103:8080": ('192.168.56.103', 9000),
    "app1.local": ('192.168.56.103', 9001),
    "app2.local": ('192.168.56.103', 9002),
}

# Biến toàn cục để lưu trạng thái lượt quay (index) cho Round-Robin
# Ví dụ: {'app2.local': 0} -> Lần tới sẽ lấy index 1
ROUND_ROBIN_STATE = {}

def forward_request(host, port, request):
    """
    Forwards an HTTP request to a backend server and retrieves the response.

    :params host (str): IP address of the backend server.
    :params port (int): port number of the backend server.
    :params request (str): incoming HTTP request.

    :rtype bytes: Raw HTTP response from the backend server. If the connection
                  fails, returns a 404 Not Found response.
    """

    backend = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        backend.connect((host, port))
        backend.sendall(request.encode())
        response = b""
        while True:
            chunk = backend.recv(4096)
            if not chunk:
                break
            response += chunk
        return response
    except socket.error as e:
      print("Socket error: {}".format(e))
      return (
            "HTTP/1.1 404 Not Found\r\n"
            "Content-Type: text/plain\r\n"
            "Content-Length: 13\r\n"
            "Connection: close\r\n"
            "\r\n"
            "404 Not Found"
        ).encode('utf-8')


def resolve_routing_policy(hostname, routes):
    """
    Handles an routing policy to return the matching proxy_pass.
    ... (Giữ nguyên docstring)
    """
    # Sử dụng biến toàn cục để theo dõi lượt quay
    global ROUND_ROBIN_STATE

    if ':' in hostname:
        hostname = hostname.split(':')[0]
    print(hostname)
    proxy_map, policy = routes.get(hostname,('127.0.0.1:9000','round-robin'))
    # print proxy_map # (Có thể comment lại cho đỡ rối log)
    # print policy

    proxy_host = ''
    proxy_port = '9000'
    
    if isinstance(proxy_map, list):
        if len(proxy_map) == 0:
            print("[Proxy] Emtpy resolved routing of hostname {}".format(hostname))
            proxy_host = '127.0.0.1'
            proxy_port = '9000'
            
        elif len(proxy_map) == 1:
            # Trường hợp chỉ có 1 server (VD: app1.local)
            proxy_host, proxy_port = proxy_map[0].split(":", 1)
            
        else:
            # --- [TODO 1: IMPLEMENT ROUND-ROBIN] ---
            # Đây là nơi xử lý app2.local (có nhiều link)
            
            # 1. Lấy index hiện tại, nếu chưa có thì mặc định là 0
            current_index = ROUND_ROBIN_STATE.get(hostname, 0)
            
            # 2. Lấy server tại index đó
            selected_target = proxy_map[current_index]
            print("[Proxy Policy] Round-Robin selected: {} (Index: {})".format(selected_target, current_index))
            
            # 3. Tách IP và Port
            proxy_host, proxy_port = selected_target.split(":", 1)
            
            # 4. Cập nhật index cho lần sau (quay vòng)
            next_index = (current_index + 1) % len(proxy_map)
            ROUND_ROBIN_STATE[hostname] = next_index
            # ----------------------------------------
            
    else:
        print("[Proxy] resolve route of hostname {} is a singulair to".format(hostname))
        proxy_host, proxy_port = proxy_map.split(":", 1)

    return proxy_host, proxy_port

def handle_client(ip, port, conn, addr, routes):
    """
    Handles an individual client connection by parsing the request,
    determining the target backend, and forwarding the request.

    The handler extracts the Host header from the request to
    matches the hostname against known routes. In the matching
    condition,it forwards the request to the appropriate backend.

    The handler sends the backend response back to the client or
    returns 404 if the hostname is unreachable or is not recognized.

    :params ip (str): IP address of the proxy server.
    :params port (int): port number of the proxy server.
    :params conn (socket.socket): client connection socket.
    :params addr (tuple): client address (IP, port).
    :params routes (dict): dictionary mapping hostnames and location.
    """
    try:
        request = conn.recv(1024).decode()
        
        # Extract hostname
        hostname = None
        for line in request.splitlines():
            if line.lower().startswith('host:'):
                hostname = line.split(':', 1)[1].strip()
                break
        
        if not hostname:
            hostname = "localhost"  # Default hostname if not found
        
        print("[Proxy] {} at Host: {}".format(addr, hostname))

        # Resolve the matching destination in routes and convert port to integer value
        resolved_host, resolved_port = resolve_routing_policy(hostname, routes)
        try:
            resolved_port = int(resolved_port)
        except ValueError:
            print("Not a valid integer")
            resolved_port = 9000

        if resolved_host:
            print("[Proxy] Host name {} is forwarded to {}:{}".format(hostname, resolved_host, resolved_port))
            response = forward_request(resolved_host, resolved_port, request)        
        else:
            response = (
                "HTTP/1.1 404 Not Found\r\n"
                "Content-Type: text/plain\r\n"
                "Content-Length: 13\r\n"
                "Connection: close\r\n"
                "\r\n"
                "404 Not Found"
            ).encode('utf-8')
            
        conn.sendall(response)
        conn.close()
        
    except Exception as e:
        print("[Proxy] Error handling client {}: {}".format(addr, e))
        try:
            error_response = (
                "HTTP/1.1 500 Internal Server Error\r\n"
                "Content-Type: text/plain\r\n"
                "Content-Length: 21\r\n"
                "Connection: close\r\n"
                "\r\n"
                "Internal Server Error"
            ).encode('utf-8')
            conn.sendall(error_response)
            conn.close()
        except:
            pass

def run_proxy(ip, port, routes):
    """
    Starts the proxy server and listens for incoming connections. 

    The process dinds the proxy server to the specified IP and port.
    In each incomping connection, it accepts the connections and
    spawns a new thread for each client using `handle_client`.
 

    :params ip (str): IP address to bind the proxy server.
    :params port (int): port number to listen on.
    :params routes (dict): dictionary mapping hostnames and location.

    """

    proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) # Thêm cái này để tránh lỗi 'Address already in use' khi restart nhanh

    try:
        proxy.bind((ip, port))
        proxy.listen(50)
        print("[Proxy] Listening on IP {} port {}".format(ip,port))
        while True:
            conn, addr = proxy.accept()
            
            # --- [TODO 2: IMPLEMENT MULTI-THREADING] ---
            # Tạo luồng mới để xử lý kết nối, giúp Proxy không bị block
            
            t = threading.Thread(target=handle_client, args=(ip, port, conn, addr, routes))
            t.daemon = True # Set daemon để thread tự tắt khi chương trình chính tắt
            t.start()
            
            # -------------------------------------------
            
    except socket.error as e:
      print("Socket error: {}".format(e))

def create_proxy(ip, port, routes):
    run_proxy(ip, port, routes)