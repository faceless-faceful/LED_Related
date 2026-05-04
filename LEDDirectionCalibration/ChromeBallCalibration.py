import cv2
import numpy as np
from pathlib import Path
import json

# ── 配置（根据你的实际场景填写）──────────────────────
SPHERE_CENTER = np.array([0.0, 0.0, 1.7])   # 球心世界坐标，单位米
SPHERE_RADIUS = 0.12                          # 球半径，米
CAMERA_POS    = np.array([2.0, 0.0, 1.7])    # 相机光心世界坐标
IMAGE_DIR     = Path("./calibration_images") # 每个LED一张图
LED_COUNT     = 30
# ──────────────────────────────────────────────────────


def load_calibration():
    with open("./IphoneCalibration/intrinsics.json") as f:
        intr = json.load(f)
    with open("./IphoneCalibration/extrinsics.json") as f:
        extr = json.load(f)

    K               = np.array(intr["K"])
    dist            = np.array(intr["dist"])
    R_cam_to_world  = np.array(extr["R_cam_to_world"])
    camera_pos      = np.array(extr["camera_pos_world"])
    return K, dist, R_cam_to_world, camera_pos


# 相机内参（需要提前标定，或从相机规格读取）
# 用 cv2.calibrateCamera 标定，这里先用近似值
FOCAL_LENGTH_PX = 2000   # 像素
IMAGE_W, IMAGE_H = 3840, 2160
CX, CY = IMAGE_W / 2, IMAGE_H / 2

K = np.array([
    [FOCAL_LENGTH_PX, 0,              CX],
    [0,               FOCAL_LENGTH_PX, CY],
    [0,               0,              1 ]
])

def find_highlight_center(image_path):
    """
    在图像中找到镀铬球上的高光点中心像素坐标
    返回 (u, v) 像素坐标，图像中心为原点
    """
    img = cv2.imread(str(image_path))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 对亮度做阈值，只保留极亮区域（高光）
    _, thresh = cv2.threshold(gray, 240, 255, cv2.THRESH_BINARY)

    # 形态学操作去噪
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)

    # 找轮廓，取最大的（就是高光点）
    contours, _ = cv2.findContours(
        thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return None

    largest = max(contours, key=cv2.contourArea)
    M = cv2.moments(largest)
    if M["m00"] == 0:
        return None

    u = M["m10"] / M["m00"]  # 像素x
    v = M["m01"] / M["m00"]  # 像素y
    return np.array([u, v])


def find_sphere_center_in_image(bg_image_path):
    """
    在所有LED关闭的背景图中，检测镀铬球的像素圆心和半径
    用于后续把像素坐标转换为球面坐标
    """
    img = cv2.imread(str(bg_image_path))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray_blur = cv2.GaussianBlur(gray, (9, 9), 2)

    circles = cv2.HoughCircles(
        gray_blur,
        cv2.HOUGH_GRADIENT,
        dp=1,
        minDist=100,
        param1=50,
        param2=30,
        minRadius=30,
        maxRadius=200
    )

    if circles is None:
        raise ValueError("未能检测到球体，检查图像和参数")

    circles = np.round(circles[0, :]).astype(int)
    # 取置信度最高的第一个
    cx, cy, r = circles[0]
    return np.array([cx, cy], dtype=float), float(r)


def pixel_to_ray(u, v):
    """
    将图像像素坐标转换为相机坐标系下的射线方向（世界坐标）
    假设相机朝向 -Z 方向（根据你的相机摆放调整）
    """
    # 归一化相机坐标
    x_cam = (u - CX) / FOCAL_LENGTH_PX
    y_cam = (v - CY) / FOCAL_LENGTH_PX
    z_cam = 1.0

    ray_cam = np.array([x_cam, y_cam, z_cam])
    ray_cam = ray_cam / np.linalg.norm(ray_cam)

    # 转换到世界坐标（这里假设相机朝向世界-X方向，根据实际调整）
    # 实际使用时用相机外参矩阵 R_cam_to_world @ ray_cam
    # 简化版：相机朝向球心
    cam_to_sphere = SPHERE_CENTER - CAMERA_POS
    cam_to_sphere /= np.linalg.norm(cam_to_sphere)

    # 构建相机坐标系（简化：假设相机竖直放置）
    forward = cam_to_sphere
    world_up = np.array([0, 0, 1])
    right = np.cross(forward, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)

    R = np.stack([right, up, forward], axis=1)  # (3,3)
    ray_world = R @ ray_cam
    return ray_world / np.linalg.norm(ray_world)


def ray_sphere_intersect(ray_origin, ray_dir, sphere_center, sphere_radius):
    """
    射线与球的交点（取近交点）
    返回交点坐标
    """
    oc = ray_origin - sphere_center
    a = np.dot(ray_dir, ray_dir)
    b = 2.0 * np.dot(oc, ray_dir)
    c = np.dot(oc, oc) - sphere_radius ** 2
    discriminant = b * b - 4 * a * c

    if discriminant < 0:
        return None  # 射线未击中球

    t = (-b - np.sqrt(discriminant)) / (2.0 * a)
    if t < 0:
        t = (-b + np.sqrt(discriminant)) / (2.0 * a)
    if t < 0:
        return None

    return ray_origin + t * ray_dir


def compute_led_direction(highlight_uv, sphere_img_center, sphere_img_radius):
    """
    从高光点像素坐标推算LED方向向量
    
    highlight_uv:      高光点像素 (u, v)
    sphere_img_center: 球在图像中的圆心像素
    sphere_img_radius: 球在图像中的像素半径
    """
    # Step 1: 高光点对应的射线方向（世界坐标）
    ray_dir = pixel_to_ray(highlight_uv[0], highlight_uv[1])

    # Step 2: 射线与球的交点P（反射点）
    P = ray_sphere_intersect(CAMERA_POS, ray_dir, SPHERE_CENTER, SPHERE_RADIUS)
    if P is None:
        return None

    # Step 3: 球面法线 N
    N = (P - SPHERE_CENTER) / np.linalg.norm(P - SPHERE_CENTER)

    # Step 4: 视线方向 V（从球面点指向相机）
    V = (CAMERA_POS - P) / np.linalg.norm(CAMERA_POS - P)

    # Step 5: 反射定律推算入射方向 L
    # V = 2(L·N)N - L  =>  L = 2(V·N)N - V
    L = 2 * np.dot(V, N) * N - V
    L = L / np.linalg.norm(L)

    return L  # 这就是LED相对于球心（演员位置）的方向


def run_calibration():
    """
    主标定流程：读取每个LED的图像，计算方向向量
    """
    # 先检测球在图像中的位置（用背景图）
    bg_path = IMAGE_DIR / "background.jpg"  # 所有LED关闭时拍的图
    sphere_center_px, sphere_radius_px = find_sphere_center_in_image(bg_path)
    print(f"球像素圆心: {sphere_center_px}, 半径: {sphere_radius_px:.1f}px")

    led_directions = {}

    for i in range(LED_COUNT):
        img_path = IMAGE_DIR / f"led_{i:02d}.jpg"
        if not img_path.exists():
            print(f"  LED {i}: 图像不存在，跳过")
            continue

        highlight = find_highlight_center(img_path)
        if highlight is None:
            print(f"  LED {i}: 未找到高光点")
            continue

        direction = compute_led_direction(
            highlight, sphere_center_px, sphere_radius_px
        )
        if direction is None:
            print(f"  LED {i}: 方向计算失败")
            continue

        led_directions[i] = direction.tolist()

        az = np.degrees(np.arctan2(direction[1], direction[0]))
        el = np.degrees(np.arcsin(direction[2]))
        print(f"  LED {i:2d}: 方位角={az:+6.1f}°  仰角={el:+5.1f}°  "
              f"vec=[{direction[0]:+.3f}, {direction[1]:+.3f}, {direction[2]:+.3f}]")

    # 保存标定结果
    output = {
        "led_count": LED_COUNT,
        "sphere_center_world": SPHERE_CENTER.tolist(),
        "camera_pos_world": CAMERA_POS.tolist(),
        "directions": led_directions
    }
    with open("led_calibration.json", "w") as f:
        json.dump(output, f, indent=2)

    print(f"\n标定完成，{len(led_directions)}/{LED_COUNT} 个LED成功")
    print("结果已保存到 led_calibration.json")
    return led_directions


if __name__ == "__main__":
    run_calibration()