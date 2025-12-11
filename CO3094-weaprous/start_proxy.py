# start_proxy.py
import argparse
import re
# FIX: Python 3 uses urllib.parse instead of urlparse
from urllib.parse import urlparse
from daemon import create_proxy

PROXY_PORT = 8080

def parse_virtual_hosts(config_file):
    """
    Parses virtual host blocks from a config file.
    """
    try:
        with open(config_file, 'r') as f:
            config_text = f.read()
    except IOError:
        print(f"Error: Config file {config_file} not found.")
        return {}

    # Match each host block
    host_blocks = re.findall(r'host\s+"([^"]+)"\s*\{(.*?)\}', config_text, re.DOTALL)

    routes = {}
    for host, block in host_blocks:
        # Find all proxy_pass entries
        proxy_passes = re.findall(r'proxy_pass\s+http://([^\s;]+);', block)
        
        # Find dist_policy if present
        policy_match = re.search(r'dist_policy\s+(\w+)', block)
        if policy_match:
            dist_policy_map = policy_match.group(1)
        else: 
            dist_policy_map = 'round-robin'
            
        # TODO Implementation:
        # Nếu chỉ có 1 proxy_pass, lưu dạng string/tuple đơn
        # Nếu có nhiều, lưu cả list để Proxy xử lý Load Balancing
        if len(proxy_passes) == 1:
            routes[host] = (proxy_passes[0], dist_policy_map)
            print(f"[Config] Host {host} mapped to {proxy_passes[0]}")
        elif len(proxy_passes) > 1:
            routes[host] = (proxy_passes, dist_policy_map)
            print(f"[Config] Host {host} load-balanced to {proxy_passes}")
        else:
            print(f"[Config] Warning: Host {host} has no proxy_pass defined.")

    return routes

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog='Proxy', description='', epilog='Proxy daemon')
    parser.add_argument('--server-ip', default='0.0.0.0')
    parser.add_argument('--server-port', type=int, default=PROXY_PORT)
 
    args = parser.parse_args()
    ip = args.server_ip
    port = args.server_port

    # Parse route config
    # Đảm bảo bạn có file config/proxy.conf hoặc tạo file giả lập để test
    try:
        routes = parse_virtual_hosts("config/proxy.conf")
    except:
        routes = {}
        print("Warning: Could not load config/proxy.conf, starting with empty routes.")

    create_proxy(ip, port, routes)