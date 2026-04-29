import cv2
import numpy as np
from pathlib import Path
import json

def highlight_center(image_path, index):
    """
    得到LED灯光中心亮点坐标
    返回 (u, v) 像素坐标，图像中心为原点
    """
    img = cv2.imread(str(image_path))
    scale = 0.5  # 缩小一半
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


    # 对亮度做阈值，只保留极亮区域（高光）
    _, thresh = cv2.threshold(gray, 235, 255, cv2.THRESH_BINARY)

    # 形态学操作去噪
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)

    # 找轮廓，取最大的（就是高光点）
    contours, _ = cv2.findContours(
        thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        print("没有定位到高亮！")
        return None
    else:
        print("高亮类型： ", type(contours), "高亮个数： ", len(contours))

    # 打印灯光所在高亮区域
    light = contours[index]
    img_vis = img.copy()
    cv2.drawContours(
        img_vis,
        [light],        # 注意要放在 list 里
        -1,               # 画所有点
        (0, 0, 255),      # 红色（BGR）
        2                 # 线宽
    )
    img_vis_small = cv2.resize(img_vis, None, fx=scale, fy=scale)
    cv2.imshow("highlight contour", img_vis_small)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    # 计算灯光中心像素坐标
    M = cv2.moments(light)
    if M["m00"] == 0:
        return None
    u = M["m10"] / M["m00"]  # 像素x
    v = M["m01"] / M["m00"]  # 像素y
    return np.array([u, v])

def visualize_centers(centers, image_size, save_path):
    """
    将多个高亮中心点可视化到同一张图中，便于观察相对位置。
    centers: list[np.ndarray]，每个元素是 [u, v]
    image_size: (height, width)
    save_path: 输出图片路径
    """
    if not centers:
        print("没有可视化的中心点。")
        return

    h, w = image_size
    canvas = np.zeros((h, w, 3), dtype=np.uint8)

    # 画图像中心十字线，辅助观察相对位置
    cx, cy = w // 2, h // 2
    cv2.line(canvas, (0, cy), (w - 1, cy), (80, 80, 80), 1)
    cv2.line(canvas, (cx, 0), (cx, h - 1), (80, 80, 80), 1)

    for i, pt in enumerate(centers):
        u, v = int(round(pt[0])), int(round(pt[1]))
        color = (0, 255, 0)
        cv2.circle(canvas, (u, v), 4, color, -1)
        cv2.putText(
            canvas,
            str(i + 1),
            (u + 6, v - 6),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(save_path), canvas)
    print(f"叠加可视化图片已保存：{save_path}")


if __name__ == "__main__":
    indexes = [0,0,1,0,0,0,2,0,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,1,0,0,0,0]
    IMG_DIR = Path("./data2")
    VIS_SAVE_PATH = IMG_DIR / "all_centers_overlay.png"

    indexes_idx = 0
    all_centers = []
    image_size = None
    for img_path in IMG_DIR.glob("output_00_*.png"):
        if not img_path.exists():
            print(f"图像不存在，跳过")
        
        if image_size is None:
            img_tmp = cv2.imread(str(img_path))
            if img_tmp is not None:
                image_size = img_tmp.shape[:2]

        img_idx = indexes[indexes_idx]
        highlight = highlight_center(img_path, img_idx)
        indexes_idx += 1
        if highlight is None:
            print(f"未找到高光点")
        else:
            print("图片： ", img_path,"高亮点像素坐标： ", highlight)
            all_centers.append(highlight)

    if image_size is not None:
        visualize_centers(all_centers, image_size, VIS_SAVE_PATH)
    else:
        print("没有读取到有效图片，无法生成叠加可视化结果。")


# 0,0,1,0,0,0,2,0,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,1,0,0,0,0