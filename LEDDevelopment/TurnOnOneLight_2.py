import socket
import time

def checksum(data):
    return sum(data) & 0xFF

def build_packet(cmd, data_bytes):
    packet = bytearray()
    packet += b'\x4C\x55'
    length = len(data_bytes) + 2
    packet += length.to_bytes(2, 'little')
    #packet += cmd.to_bytes(2, 'little')
    packet += cmd.to_bytes(2, 'big')
    packet += data_bytes
    #cs = checksum(packet[2:])
    cs = checksum(packet[4:])
    packet.append(cs)
    return packet

#############
DST_IP = "192.168.0.255"
DST_PORT = 8888
SOURCE_IP = "192.168.0.100"
SOURCE_PORT = 8888
#############

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
# 
sock.bind((SOURCE_IP, SOURCE_PORT))

# 1. 切装调模式
pkt_mode = build_packet(0x0255, b'\x00')
sock.sendto(pkt_mode, (DST_IP, DST_PORT))

time.sleep(0.1)

# 2. 点灯

##########
NONE_AREA = 0x00
CENTRE_AREA = 0x01
ANNULAR_AREA = 0x02
EDGE_AREA = 0x04
ALL_AREA = 0x07

NONE_CHANNEL = 0x00
R_CHANNEL = 0x01
G_CHANNEL = 0x02
B_CHANNEL = 0x04
W_CHANNEL = 0x08
A_CHANNEL = 0x10
C_CHANNEL = 0x20
ALL_CHANNEL = 0xFF

ON_STATE = 0x01
OFF_STATE = 0x00
##########

light_id = 1
region = ALL_AREA
channel = W_CHANNEL
brightness = 0x14
state = OFF_STATE

data = bytearray()
data += light_id.to_bytes(2, 'little')
data += bytes([region])
data += bytes([channel])
data += brightness.to_bytes(2, 'little')
data += bytes([state])

pkt_light = build_packet(0x1000, data)
sock.sendto(pkt_light, (DST_IP, DST_PORT))

time.sleep(0.05)

# # 3. 提交执行（关键！！）
# pkt_commit = build_packet(0x0555, b'\xFF\xFF')
# sock.sendto(pkt_commit, (UDP_IP, UDP_PORT))

print("DONE")