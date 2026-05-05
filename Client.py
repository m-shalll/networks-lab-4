from Reliability import ReliableUDP

def run_client_get(server_host='127.0.0.1', server_port=8080, path='/'):
    client = ReliableUDP('127.0.0.1', 9090)
    client.connect(server_host, server_port)

    request  = f"GET {path} HTTP/1.0\r\n"
    request += f"Host: {server_host}\r\n"
    request += "Connection: close\r\n"
    request += "\r\n"

    print(f"\n[CLIENT] Sending GET {path}")
    client.send(request)

    response = client.recv()
    client.close()

    if response:
        print("\n[CLIENT] Response received:")
        print(response.decode(errors='replace'))
    return response

def run_client_post(server_host='127.0.0.1', server_port=8080,
                    path='/', body='name=Alice&score=100'):
    client = ReliableUDP('127.0.0.1', 9091)
    client.connect(server_host, server_port)

    body_bytes = body.encode()
    request  = f"POST {path} HTTP/1.0\r\n"
    request += f"Host: {server_host}\r\n"
    request += f"Content-Type: application/x-www-form-urlencoded\r\n"
    request += f"Content-Length: {len(body_bytes)}\r\n"
    request += "Connection: close\r\n"
    request += "\r\n"
    request += body

    print(f"\n[CLIENT] Sending POST {path}")
    client.send(request)

    response = client.recv()
    client.close()

    if response:
        print("\n[CLIENT] Response received:")
        print(response.decode(errors='replace'))
    return response

if __name__ == '__main__':
    run_client_get('127.0.0.1', 8080, '/')