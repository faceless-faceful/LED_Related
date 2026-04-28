import socket
import time

def checksum(data):
    return sum(data) & 0xFF

def build_packet(cmd, data_bytes):
    packet = bytearray()
    packet += b'\x4C\x55'
    length = len(data_bytes) + 2
    packet += length.to_bytes(2, 'little')
    packet += cmd.to_bytes(2, 'little')
    packet += data_bytes
    cs = checksum(packet[2:])
    packet.append(cs)
    return packet


UDP_IP = "192.168.0.255"
UDP_PORT = 8888

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

# 1. 切装调模式
pkt_mode = build_packet(0x0255, b'\x00')
sock.sendto(pkt_mode, (UDP_IP, UDP_PORT))

time.sleep(0.1)

# 2. 点灯
light_id = 1
region = 0x02
channel = 0x08
brightness = 10
state = 0x01

data = bytearray()
data += light_id.to_bytes(2, 'little')
data += bytes([region])
data += bytes([channel])
data += brightness.to_bytes(2, 'little')
data += bytes([state])

pkt_light = build_packet(0x1000, data)
sock.sendto(pkt_light, (UDP_IP, UDP_PORT))

time.sleep(0.05)

# 3. 提交执行（关键！！）
pkt_commit = build_packet(0x0555, b'\xFF\xFF')
sock.sendto(pkt_commit, (UDP_IP, UDP_PORT))

print("DONE")