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



# 先检测球在图像中的位置（用背景图）
IMAGE_DIR = Path("./data2")
bg_path = IMAGE_DIR / "output_00_00_19.png" 
sphere_center_px, sphere_radius_px = find_sphere_center_in_image(bg_path)