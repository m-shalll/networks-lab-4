import os
from Reliability import ReliableUDP


WWW_ROOT = "./www"  # put your files here

def parse_http_request(raw_data):
    """Parse raw bytes into method, path, headers, body."""
    text = raw_data.decode(errors='replace')
    # Split headers from body
    if '\r\n\r\n' in text:
        header_section, body = text.split('\r\n\r\n', 1)
    else:
        header_section, body = text, ''

    lines = header_section.split('\r\n')
    request_line = lines[0].split()
    method = request_line[0] if len(request_line) > 0 else ''
    path   = request_line[1] if len(request_line) > 1 else '/'

    headers = {}
    for line in lines[1:]:
        if ': ' in line:
            k, v = line.split(': ', 1)
            headers[k.strip()] = v.strip()

    return method, path, headers, body

def build_http_response(status_code, status_text, body, content_type='text/html'):
    """Build a minimal HTTP/1.0 response."""
    if isinstance(body, str):
        body = body.encode()
    response  = f"HTTP/1.0 {status_code} {status_text}\r\n"
    response += f"Content-Type: {content_type}\r\n"
    response += f"Content-Length: {len(body)}\r\n"
    response += "Connection: close\r\n"
    response += "\r\n"
    return response.encode() + body

def handle_get(path):
    """Serve a file from WWW_ROOT."""
    if path == '/':
        path = '/index.html'
    file_path = os.path.join(WWW_ROOT, path.lstrip('/'))

    if os.path.isfile(file_path):
        with open(file_path, 'rb') as f:
            body = f.read()
        # Guess content type
        if file_path.endswith('.html'):
            ct = 'text/html'
        elif file_path.endswith('.css'):
            ct = 'text/css'
        elif file_path.endswith('.js'):
            ct = 'application/javascript'
        else:
            ct = 'application/octet-stream'
        return build_http_response(200, 'OK', body, ct)
    else:
        body = f"<h1>404 Not Found</h1><p>{path} does not exist.</p>"
        return build_http_response(404, 'Not Found', body)

def handle_post(path, body):
    """Echo back what was posted (extend as needed)."""
    response_body = f"<h1>POST received</h1><pre>{body}</pre>"
    return build_http_response(200, 'OK', response_body)

def run_server(host='127.0.0.1', port=8080):
    os.makedirs(WWW_ROOT, exist_ok=True)
    # Create a default index if missing
    index = os.path.join(WWW_ROOT, 'index.html')
    if not os.path.exists(index):
        with open(index, 'w') as f:
            f.write("<h1>Hello from Reliable UDP HTTP Server!</h1>")

    print(f"[SERVER] Listening on {host}:{port}")
    while True:
        conn = ReliableUDP(host, port)
        conn.accept()
        print("[SERVER] Client connected, waiting for request...")

        # Receive the full HTTP request
        raw_request = conn.recv()
        if raw_request is None:
            conn.close()
            continue

        method, path, headers, body = parse_http_request(raw_request)
        print(f"[SERVER] {method} {path}")

        if method == 'GET':
            response = handle_get(path)
        elif method == 'POST':
            response = handle_post(path, body)
        else:
            response = build_http_response(405, 'Method Not Allowed', '<h1>405</h1>')

        conn.send(response)
        conn.close()
        print("[SERVER] Response sent, connection closed\n")

if __name__ == '__main__':
    run_server('127.0.0.1', 9090)