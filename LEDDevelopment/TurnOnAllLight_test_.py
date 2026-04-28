import socket
import time
import csv
from pathlib import Path

# ── 工具函数 ────────────────────────────────────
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
sock.settimeout(1.0)

# ── 30盏灯的配置表（从 CSV 读取前 30 条）────────
# 每盏灯：id, cie_x, cie_y, brightness
# cie_x / cie_y = CIE1931色坐标 × 10000 后的整数
# 例：暖白光 D65 (0.3127, 0.3290) → x=3127, y=3290
# brightness 范围 0～2480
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
                }
            )
            if len(lights) >= limit:
                break
    return lights

csv_file = Path(__file__).resolve().parent / "zhaolusi.csv"
LIGHTS = load_lights_from_csv(csv_file, limit=30)

# ── 步骤1：切换到重光照测试模式 ─────────────────
pkt_mode = build_packet(0x0255, b'\x10')  # 0x10 = 重光照测试模式
sock.sendto(pkt_mode, (DST_IP, DST_PORT))
time.sleep(0.1)

# ── 步骤2：逐灯发送参数（每灯一条指令）──────────
for light in LIGHTS:
    data = bytearray()
    data += light["id"].to_bytes(2, 'little')      # 光源ID   2字节
    data += light["x"].to_bytes(2, 'little')       # 色坐标X  2字节
    data += light["y"].to_bytes(2, 'little')       # 色坐标Y  2字节
    data += light["brightness"].to_bytes(2, 'little') # 亮度     2字节
    data += bytes([0x01])                        # 状态：开  1字节

    pkt = build_packet(0x0200, data)
    sock.sendto(pkt, (DST_IP, DST_PORT))
    time.sleep(0.02)  # 每灯间隔20ms，共30灯约600ms

    # 控制器可能返回：LUSTER_HEAD + Len + Cmd + 数据包序 + 分包号 + 配置状态 + ChackSum
    try:
        resp, _ = sock.recvfrom(1024)
        if len(resp) >= 11 and resp[0:2] == b"LU":
            status = resp[9]
            if status == 0x01:
                print(f"灯 {light['id']} 配置成功")
            elif status == 0x00:
                print(f"灯 {light['id']} 配置失败")
            else:
                print(f"灯 {light['id']} 配置状态未知 0x{status:02X}")
        else:
            print(f"灯 {light['id']} 收到响应但格式不符合预期")
    except socket.timeout:
        print(f"灯 {light['id']} 未收到响应（超时）")

print("测试模式：30灯参数下发完成")