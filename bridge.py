import socket
import threading
from Reliability import ReliableUDP

BRIDGE_HOST = '127.0.0.1'
BRIDGE_PORT = 9090        # browser connects here (TCP)
UDP_SERVER_HOST = '127.0.0.1'
UDP_SERVER_PORT = 9090    # your UDP server listens here

def handle_browser(tcp_conn, addr):
    print(f"[BRIDGE] Browser connected from {addr}")

    # 1. Read the browser's HTTP request over real TCP
    request = b''
    tcp_conn.settimeout(2.0)
    try:
        while True:
            chunk = tcp_conn.recv(4096)
            if not chunk:
                break
            request += chunk
    except socket.timeout:
        pass

    if not request:
        tcp_conn.close()
        return

    print(f"[BRIDGE] Got request:\n{request.decode(errors='replace')}")

    # 2. Forward it to your UDP server using ReliableUDP
    udp_client = ReliableUDP(BRIDGE_HOST, 0)  # 0 = OS picks a free port
    udp_client.connect(UDP_SERVER_HOST, UDP_SERVER_PORT)
    udp_client.send(request)

    # 3. Get the response from your UDP server
    response = udp_client.recv()
    udp_client.close()

    # 4. Send the response back to the browser over real TCP
    if response:
        tcp_conn.sendall(response)
        print(f"[BRIDGE] Response sent to browser")

    tcp_conn.close()

def run_bridge():
    tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    tcp_sock.bind((BRIDGE_HOST, BRIDGE_PORT))
    tcp_sock.listen(5)
    print(f"[BRIDGE] Listening for browsers on {BRIDGE_HOST}:{BRIDGE_PORT}")

    while True:
        conn, addr = tcp_sock.accept()
        t = threading.Thread(target=handle_browser, args=(conn, addr))
        t.daemon = True
        t.start()

if __name__ == '__main__':
    run_bridge()