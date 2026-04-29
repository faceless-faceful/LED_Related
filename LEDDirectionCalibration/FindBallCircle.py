import cv2
import numpy as np
from pathlib import Path
import json

def find_sphere_center_in_image(bg_image_path):
    """
    检测镀铬球的像素圆心和半径
    会可视化圆心和圆形
    返回圆心坐标和半径
    """
    print(f"IMAGE: {bg_image_path}")
    if not bg_image_path.exists():
        print(f"图像不存在，跳过")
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

    # 在原图中可视化圆心（红点）并标注圆心和半径
    vis = img.copy()
    cv2.circle(vis, (cx, cy), r, (255, 0, 0), 2)
    cv2.circle(vis, (cx, cy), 5, (0, 0, 255), -1)
    label = f"(({cx}, {cy}), {r})"
    text_pos = (cx + 10, cy - 10)
    cv2.putText(
        vis,
        label,
        text_pos,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 0, 255),
        2,
        cv2.LINE_AA
    )

    scale = 0.5  # 仅用于显示缩放
    vis_small = cv2.resize(vis, None, fx=scale, fy=scale)
    cv2.imshow("sphere center visualization", vis_small)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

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



if __name__ == "__main__":
    # 先检测球在图像中的位置（用背景图）
    IMAGE_DIR = Path("./data2")
    bg_path = IMAGE_DIR / "output_00_00_19.png" 
    sphere_center_px, sphere_radius_px = find_sphere_center_in_image(bg_path)