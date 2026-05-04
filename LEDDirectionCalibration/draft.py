# 在 led_calibration.py 开头加载标定文件
import json
import numpy as np

def load_calibration():
    with open("intrinsics.json") as f:
        intr = json.load(f)
    with open("extrinsics.json") as f:
        extr = json.load(f)

    K               = np.array(intr["K"])
    dist            = np.array(intr["dist"])
    R_cam_to_world  = np.array(extr["R_cam_to_world"])
    camera_pos      = np.array(extr["camera_pos_world"])
    return K, dist, R_cam_to_world, camera_pos


def pixel_to_ray(u, v, K, dist, R_cam_to_world):
    """
    真实版本：用标定内参和外参计算世界坐标系射线
    """
    # Step 1: 畸变矫正（把畸变像素坐标变成理想坐标）
    pts = np.array([[[u, v]]], dtype=np.float64)
    pts_undist = cv2.undistortPoints(pts, K, dist, P=K)
    u_u = pts_undist[0, 0, 0]
    v_u = pts_undist[0, 0, 1]

    # Step 2: 反投影到相机坐标系
    ray_cam = np.linalg.inv(K) @ np.array([u_u, v_u, 1.0])
    ray_cam /= np.linalg.norm(ray_cam)

    # Step 3: 旋转到世界坐标系
    ray_world = R_cam_to_world @ ray_cam
    return ray_world / np.linalg.norm(ray_world)


def run_calibration():
    K, dist, R_cam_to_world, CAMERA_POS = load_calibration()

    bg_path = IMAGE_DIR / "background.jpg"
    sphere_center_px, sphere_radius_px = find_sphere_center_in_image(bg_path)

    led_directions = {}
    for i in range(LED_COUNT):
        img_path = IMAGE_DIR / f"led_{i:02d}.jpg"
        if not img_path.exists():
            continue

        highlight = find_highlight_center(img_path)
        if highlight is None:
            continue

        # 使用真实标定参数
        ray_dir = pixel_to_ray(highlight[0], highlight[1], K, dist, R_cam_to_world)

        P = ray_sphere_intersect(CAMERA_POS, ray_dir, SPHERE_CENTER, SPHERE_RADIUS)
        if P is None:
            continue

        N = (P - SPHERE_CENTER) / np.linalg.norm(P - SPHERE_CENTER)
        V = (CAMERA_POS - P) / np.linalg.norm(CAMERA_POS - P)
        L = 2 * np.dot(V, N) * N - V
        L /= np.linalg.norm(L)

        led_directions[i] = L.tolist()
        az = np.degrees(np.arctan2(L[1], L[0]))
        el = np.degrees(np.arcsin(L[2]))
        print(f"  LED {i:2d}: az={az:+6.1f}° el={el:+5.1f}°")

    with open("led_calibration.json", "w") as f:
        json.dump({"directions": led_directions}, f, indent=2)