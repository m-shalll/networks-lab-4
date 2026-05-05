import struct

# Header: flags(1B) + seq(4B) + ack(4B) + checksum(2B) + data_len(2B) = 13 bytes
HEADER_FORMAT = '!BIIHH'
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  # 13 bytes

class Packet:
    SYN    = 0x01
    ACK    = 0x02
    FIN    = 0x04
    SYNACK = 0x03  # SYN | ACK

    def __init__(self, flags=0, seq_num=0, ack_num=0, data=b''):
        self.flags    = flags
        self.seq_num  = seq_num
        self.ack_num  = ack_num
        self.data     = data if isinstance(data, bytes) else data.encode()
        self.checksum = 0

    def compute_checksum(self):
        # Pack header with checksum=0, then sum all bytes including data
        header = struct.pack(HEADER_FORMAT, self.flags, self.seq_num,
                             self.ack_num, 0, len(self.data))
        total = sum(header + self.data)
        return total & 0xFFFF  # keep lower 16 bits

    def pack(self):
        self.checksum = self.compute_checksum()
        header = struct.pack(HEADER_FORMAT, self.flags, self.seq_num,
                             self.ack_num, self.checksum, len(self.data))
        return header + self.data

    @staticmethod
    def unpack(raw_bytes):
        header = raw_bytes[:HEADER_SIZE]
        flags, seq_num, ack_num, checksum, data_len = struct.unpack(HEADER_FORMAT, header)
        data = raw_bytes[HEADER_SIZE:HEADER_SIZE + data_len]
        pkt = Packet(flags, seq_num, ack_num, data)
        pkt.checksum = checksum
        return pkt

    def is_valid(self):
        # Recompute and compare
        return self.compute_checksum() == self.checksum

    def __repr__(self):
        flag_str = []
        if self.flags & Packet.SYN: flag_str.append('SYN')
        if self.flags & Packet.ACK: flag_str.append('ACK')
        if self.flags & Packet.FIN: flag_str.append('FIN')
        return (f"Packet(flags={'+'.join(flag_str) or 'DATA'}, "
                f"seq={self.seq_num}, ack={self.ack_num}, "
                f"len={len(self.data)}, valid={self.is_valid()})")