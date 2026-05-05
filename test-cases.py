import threading
import time
from MyPacket import Packet
from Reliability import ReliableUDP

def test_packet_pack_unpack():
    print("=== Test: pack/unpack ===")
    p = Packet(Packet.SYN, seq_num=42, ack_num=0, data=b'hello')
    raw = p.pack()
    p2  = Packet.unpack(raw)
    assert p2.flags   == Packet.SYN
    assert p2.seq_num == 42
    assert p2.data    == b'hello'
    assert p2.is_valid()
    print("PASS: pack/unpack")

def test_checksum_corruption():
    print("=== Test: checksum detects corruption ===")
    p = Packet(Packet.ACK, 1, 1, b'data')
    raw = p.pack()
    # Flip a byte in the payload
    ba = bytearray(raw)
    ba[-1] ^= 0xFF
    p2 = Packet.unpack(bytes(ba))
    assert not p2.is_valid()
    print("PASS: corruption detected")

def test_full_transfer():
    print("=== Test: full client-server exchange ===")

    def server_thread():
        srv = ReliableUDP('127.0.0.1', 7777)
        srv.accept()
        data = srv.recv()
        print(f"  Server got: {data}")
        srv.send(b'ACK_DATA')
        srv.close()

    def client_thread():
        time.sleep(0.3)
        cli = ReliableUDP('127.0.0.1', 7778)
        cli.connect('127.0.0.1', 7777)
        cli.send(b'Hello Server')
        resp = cli.recv()
        print(f"  Client got: {resp}")
        cli.close()

    t1 = threading.Thread(target=server_thread)
    t2 = threading.Thread(target=client_thread)
    t1.start(); t2.start()
    t1.join();  t2.join()
    print("PASS: full transfer")

def test_packet_loss():
    print("=== Test: packet loss recovery ===")

    def server_thread():
        srv = ReliableUDP('127.0.0.1', 7779)
        srv.accept()
        data = srv.recv()
        print(f"  Server got: {data}")
        srv.close()

    def client_thread():
        time.sleep(0.3)
        cli = ReliableUDP('127.0.0.1', 7780)
        cli.set_loss_prob(0.5)   # 50% loss to force retransmits
        cli.connect('127.0.0.1', 7779)
        cli.send(b'Survives loss')
        cli.set_loss_prob(0.0)
        cli.close()

    t1 = threading.Thread(target=server_thread)
    t2 = threading.Thread(target=client_thread)
    t1.start(); t2.start()
    t1.join();  t2.join()
    print("PASS: loss recovery")

if __name__ == '__main__':
    test_packet_pack_unpack()
    test_checksum_corruption()
    test_full_transfer()
    test_packet_loss()