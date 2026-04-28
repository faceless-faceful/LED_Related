# 与TurnOnOneLight_2.py类似，但是装调模式改成重光照模式
import socket
import time
import csv
from pathlib import Path

# ── 工具函数（与原代码相同）──────────────────────
def checksum(data):
    return sum(data) & 0xFF

def build_packet(cmd, data_bytes):
    packet = bytearray()
    packet += b'\x4C\x55'
    length = len(data_bytes) + 2
    packet += length.to_bytes(2, 'little')
    packet += cmd.to_bytes(2, 'big')
    packet += data_bytes
    packet.append(checksum(packet[4:]))
    return packet

# ── 网络配置 ───────────────────────────────────
DST_IP     = "192.168.0.255"
DST_PORT   = 8888
SOURCE_IP  = "192.168.0.100"
SOURCE_PORT= 8888

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
sock.bind((SOURCE_IP, SOURCE_PORT))

# ── 30盏灯的配置表（从 CSV 读取前 30 条）────────
# 每盏灯：id, cie_x, cie_y, brightness, pulse
# pulse = 脉宽，单位10us，填0表示常亮（不配合相机频闪）
def load_lights_from_csv(csv_path, limit=30):
    lights = []
    with open(csv_path, "r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lights.append(
                {
                    "id": int(row["id"]),
                    "x": int(row["x"]),
                    "y": int(row["y"]),
                    "brightness": int(row["brightness"]),
                    "pulse": int(row["pulse"]),
                }
            )
            if len(lights) >= limit:
                break
    return lights

csv_file = Path(r"D:\CODES\LEDDevelopment\test\test\zhaolusi.csv")
LIGHTS = load_lights_from_csv(csv_file, limit=30)

# ── 构造重光照批量数据包 ──────────────────────────
# 0x0205 格式：序号(2) + 分包号(1) + 每灯8字节 × N + 补零至49灯 + 校验
# 30灯 < 49，放在分包号01里，剩余19个位置补零
def build_relighting_packet(lights, seq=1, sub=1):
    data = bytearray()
    data += seq.to_bytes(2, 'little')   # 数据包序号
    data += bytes([sub])                  # 分包号（01=灯1～49）

    for light in lights:
        data += light["x"].to_bytes(2, 'little')          # 色坐标X  2字节
        data += light["y"].to_bytes(2, 'little')          # 色坐标Y  2字节
        data += light["brightness"].to_bytes(2, 'little') # 亮度     2字节
        data += light["pulse"].to_bytes(2, 'little')      # 脉宽     2字节
        data += bytes([0x01])

    # 不足49灯的位置补零（每灯8字节）
    pad = 49 - len(lights)
    data += bytes(pad * 8)

    print(LIGHTS[:5])

    return build_packet(0x0205, data)

# ── 步骤1：切换到重光照模式 ──────────────────────
for(int i = 0; i < 5; i++){
    pkt_mode = build_packet(0x0255, bytes([0x02]))  # 0x02 = 重光照模式
    sock.sendto(pkt_mode, (DST_IP, DST_PORT))
    time.sleep(0.1)
}

# ── 步骤2：发送一个包，覆盖全部30盏灯 ───────────
pkt_lights = build_relighting_packet(LIGHTS, seq=1, sub=1)
sock.sendto(pkt_lights, (DST_IP, DST_PORT))
time.sleep(0.05)

# ── 步骤3：发送commit，所有灯同时执行 ───────────
# pkt_commit = build_packet(0x0555, b'\xFF\xFF')
# sock.sendto(pkt_commit, (DST_IP, DST_PORT))

print("正式模式：30灯同时点亮完成")