import socket
import random
import time
from MyPacket import Packet

TIMEOUT     = 2.0    # seconds before retransmit
MAX_RETRIES = 10
LOSS_PROB   = 0.0    # probability of simulated packet loss (0.0 = no loss)
CORRUPT_PROB = 0.0   # probability of simulated corruption

class ReliableUDP:
    def __init__(self, local_host, local_port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((local_host, local_port))
        self.sock.settimeout(TIMEOUT)
        self.peer = None       # (host, port) of the other side
        self.seq  = 0          # our current sequence number
        self.ack  = 0          # next expected sequence from peer
        
    #  Fault injection helpers (call these to test your implementation)   
    
    def set_loss_prob(self, p):
        global LOSS_PROB
        LOSS_PROB = p

    def set_corrupt_prob(self, p):
        global CORRUPT_PROB
        CORRUPT_PROB = p

    def _maybe_corrupt(self, raw):
        """Flip a byte to simulate corruption."""
        if CORRUPT_PROB > 0 and random.random() < CORRUPT_PROB:
            ba = bytearray(raw)
            idx = random.randint(0, len(ba) - 1)
            ba[idx] ^= 0xFF
            print("[FAULT] Packet corrupted")
            return bytes(ba)
        return raw

    def _send_raw(self, pkt, addr):
        """Pack and send, applying simulated loss/corruption."""
        raw = pkt.pack()
        raw = self._maybe_corrupt(raw)
        if LOSS_PROB > 0 and random.random() < LOSS_PROB:
            print("[FAULT] Packet lost (simulated)")
            return
        self.sock.sendto(raw, addr)
        print(f"  --> SENT     {pkt} to {addr}")

    def _recv_raw(self):
        """Receive one datagram, unpack, validate checksum."""
        raw, addr = self.sock.recvfrom(65535)
        pkt = Packet.unpack(raw)
        print(f"  <-- RECEIVED {pkt} from {addr}")
        if not pkt.is_valid():
            print("  [!] Checksum invalid — dropping packet")
            return None, addr
        return pkt, addr
        
    #  3-Way Handshake                                                    
    
    def connect(self, server_host, server_port):
        """Client side: send SYN, wait for SYNACK, send ACK."""
        self.peer = (server_host, server_port)
        self.seq  = random.randint(0, 1000)

        for attempt in range(1, MAX_RETRIES + 1):
            print(f"\n[HANDSHAKE] SYN attempt {attempt}")
            syn = Packet(Packet.SYN, self.seq, 0)
            self._send_raw(syn, self.peer)
            try:
                pkt, _ = self._recv_raw()
                if pkt and (pkt.flags == Packet.SYNACK):
                    self.ack = pkt.seq_num + 1
                    self.seq += 1
                    ack = Packet(Packet.ACK, self.seq, self.ack)
                    self._send_raw(ack, self.peer)
                    print("[HANDSHAKE] Connection established (client)")
                    return True
            except socket.timeout:
                print("[HANDSHAKE] Timeout waiting for SYNACK")

        raise ConnectionError("Could not connect: max retries exceeded")

    def accept(self):
        """Server side: wait for SYN, send SYNACK, wait for ACK."""
        print("[HANDSHAKE] Waiting for SYN...")
        while True:
            try:
                pkt, addr = self._recv_raw()
                if pkt and (pkt.flags == Packet.SYN):
                    self.peer = addr
                    self.ack  = pkt.seq_num + 1
                    self.seq  = random.randint(0, 1000)
                    synack = Packet(Packet.SYNACK, self.seq, self.ack)
                    self._send_raw(synack, self.peer)

                    # Wait for final ACK
                    try:
                        pkt2, _ = self._recv_raw()
                        if pkt2 and (pkt2.flags == Packet.ACK):
                            self.seq += 1
                            print("[HANDSHAKE] Connection established (server)")
                            return True
                    except socket.timeout:
                        print("[HANDSHAKE] Timeout waiting for final ACK, retrying...")
            except socket.timeout:
                pass
            
    #  Stop-and-Wait Send                                                 
    
    def send(self, data):
        """Send data reliably using stop-and-wait."""
        if isinstance(data, str):
            data = data.encode()

        pkt = Packet(Packet.ACK, self.seq, self.ack, data)

        for attempt in range(1, MAX_RETRIES + 1):
            self._send_raw(pkt, self.peer)
            try:
                ack_pkt, _ = self._recv_raw()
                if ack_pkt and (ack_pkt.flags == Packet.ACK) and \
                   ack_pkt.ack_num == self.seq + 1:
                    self.seq += 1
                    return True
                else:
                    print(f"[SEND] Wrong ACK or duplicate, retrying ({attempt})")
            except socket.timeout:
                print(f"[SEND] Timeout, retrying ({attempt})")

        raise ConnectionError("Send failed: max retries exceeded")
        
    #  Stop-and-Wait Receive                                              
    
    def recv(self):
        while True:
            try:
                pkt, addr = self._recv_raw()
                if pkt is None:
                    continue  # checksum failed, wait for retransmit

                # Duplicate detection
                if pkt.seq_num < self.ack:
                    print(f"[RECV] Duplicate seq={pkt.seq_num}, re-ACKing")
                    ack = Packet(Packet.ACK, self.ack, self.ack)
                    self._send_raw(ack, addr)
                    continue

                # FIN received — ACK it and signal close
                if pkt.flags == Packet.FIN:
                    ack = Packet(Packet.ACK, self.ack, pkt.seq_num + 1)
                    self._send_raw(ack, addr)
                    return None

                # Good new data packet
                self.ack = pkt.seq_num + 1
                ack = Packet(Packet.ACK, self.ack, self.ack)
                self._send_raw(ack, addr)
                return pkt.data

            except socket.timeout:
                print("[RECV] Timeout waiting for data")
                
    #  Connection Teardown                                                
    
    def close(self):
        print("\n[CLOSE] Sending FIN")
        fin = Packet(Packet.FIN, self.seq, self.ack)
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self._send_raw(fin, self.peer)
                pkt, _ = self._recv_raw()
                if pkt and pkt.flags == Packet.ACK:
                    print("[CLOSE] Connection closed")
                    break
            except socket.timeout:
                print(f"[CLOSE] Timeout waiting for FIN-ACK ({attempt})")
            except (ConnectionResetError, OSError):
                print("[CLOSE] Connection already closed by peer")
                break
        try:
            self.sock.close()
        except OSError:
            pass