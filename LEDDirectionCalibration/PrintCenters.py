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

    light = contours[index]

    # # 打印灯光所在高亮区域
    # img_vis = img.copy()
    # cv2.drawContours(
    #     img_vis,
    #     [light],        # 注意要放在 list 里
    #     -1,               # 画所有点
    #     (0, 0, 255),      # 红色（BGR）
    #     2                 # 线宽
    # )
    # img_vis_small = cv2.resize(img_vis, None, fx=scale, fy=scale)
    # cv2.imshow("highlight contour", img_vis_small)
    # cv2.waitKey(0)
    # cv2.destroyAllWindows()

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


def visualize_centers_zoomed(centers, image_size, save_path, padding=25, zoom=8):
    """
    自动截取中心点聚集区域并放大，便于观察密集点相对位置。
    centers: list[np.ndarray]，每个元素是 [u, v]
    image_size: (height, width)
    save_path: 输出图片路径
    padding: 包围盒外扩像素
    zoom: 放大倍数
    """
    if not centers:
        print("没有可放大的中心点。")
        return

    h, w = image_size
    pts = np.array(centers, dtype=np.float32)
    xs = np.clip(np.round(pts[:, 0]).astype(int), 0, w - 1)
    ys = np.clip(np.round(pts[:, 1]).astype(int), 0, h - 1)

    x_min = max(int(xs.min()) - padding, 0)
    x_max = min(int(xs.max()) + padding, w - 1)
    y_min = max(int(ys.min()) - padding, 0)
    y_max = min(int(ys.max()) + padding, h - 1)

    crop_w = x_max - x_min + 1
    crop_h = y_max - y_min + 1
    if crop_w <= 1 or crop_h <= 1:
        print("聚集区域过小，跳过放大可视化。")
        return

    crop_canvas = np.zeros((crop_h, crop_w, 3), dtype=np.uint8)
    for i, (x, y) in enumerate(zip(xs, ys)):
        rx = x - x_min
        ry = y - y_min
        cv2.circle(crop_canvas, (rx, ry), 2, (0, 255, 255), -1)
        cv2.putText(
            crop_canvas,
            str(i + 1),
            (rx + 3, ry - 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.35,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    zoomed = cv2.resize(
        crop_canvas,
        (crop_w * zoom, crop_h * zoom),
        interpolation=cv2.INTER_NEAREST,
    )

    # 放大后再加网格，便于读取微小相对位移
    for x in range(0, zoomed.shape[1], zoom):
        cv2.line(zoomed, (x, 0), (x, zoomed.shape[0] - 1), (45, 45, 45), 1)
    for y in range(0, zoomed.shape[0], zoom):
        cv2.line(zoomed, (0, y), (zoomed.shape[1] - 1, y), (45, 45, 45), 1)

    # 重画点和编号，确保网格线不会遮挡
    for i, (x, y) in enumerate(zip(xs, ys)):
        rx = (x - x_min) * zoom
        ry = (y - y_min) * zoom
        cv2.circle(zoomed, (rx, ry), max(2, zoom // 4), (0, 255, 255), -1)
        cv2.putText(
            zoomed,
            str(i + 1),
            (rx + zoom // 3, ry - zoom // 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(save_path), zoomed)
    print(
        f"聚集区域放大图已保存：{save_path} | "
        f"bbox=({x_min},{y_min})-({x_max},{y_max}), zoom={zoom}x"
    )


def visualize_selected_five_centers(
    centers_by_index, selected_indexes, image_size, save_path, padding=25, zoom=12
):
    """
    输入5个编号（0~29），仅可视化对应编号的点，并保存局部放大图。
    centers_by_index: 按原始编号顺序保存的中心点列表，允许元素为None。
    """
    if len(selected_indexes) != 5:
        raise ValueError("selected_indexes 必须恰好包含5个编号。")
    if len(set(selected_indexes)) != 5:
        raise ValueError("selected_indexes 中存在重复编号，请提供5个不同编号。")
    if any(i < 0 or i >= len(centers_by_index) for i in selected_indexes):
        raise ValueError(f"编号越界，请使用 0~{len(centers_by_index)-1}。")

    h, w = image_size
    selected_points = []
    for idx in selected_indexes:
        pt = centers_by_index[idx]
        if pt is None:
            print(f"编号 {idx} 没有有效中心点，跳过绘制。")
            continue
        selected_points.append((idx, pt))

    if not selected_points:
        print("5个编号都没有有效中心点，无法生成局部放大图。")
        return

    pts = np.array([p[1] for p in selected_points], dtype=np.float32)
    xs = np.clip(np.round(pts[:, 0]).astype(int), 0, w - 1)
    ys = np.clip(np.round(pts[:, 1]).astype(int), 0, h - 1)

    x_min = max(int(xs.min()) - padding, 0)
    x_max = min(int(xs.max()) + padding, w - 1)
    y_min = max(int(ys.min()) - padding, 0)
    y_max = min(int(ys.max()) + padding, h - 1)

    crop_w = x_max - x_min + 1
    crop_h = y_max - y_min + 1
    if crop_w <= 1 or crop_h <= 1:
        print("选中5点的区域过小，跳过放大可视化。")
        return

    crop_canvas = np.zeros((crop_h, crop_w, 3), dtype=np.uint8)
    for idx, pt in selected_points:
        u, v = int(round(pt[0])), int(round(pt[1]))
        rx = u - x_min
        ry = v - y_min
        cv2.circle(crop_canvas, (rx, ry), 2, (0, 255, 255), -1)
        cv2.putText(
            crop_canvas,
            str(idx),
            (rx + 4, ry - 4),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    zoomed = cv2.resize(
        crop_canvas,
        (crop_w * zoom, crop_h * zoom),
        interpolation=cv2.INTER_NEAREST,
    )

    for x in range(0, zoomed.shape[1], zoom):
        cv2.line(zoomed, (x, 0), (x, zoomed.shape[0] - 1), (45, 45, 45), 1)
    for y in range(0, zoomed.shape[0], zoom):
        cv2.line(zoomed, (0, y), (zoomed.shape[1] - 1, y), (45, 45, 45), 1)

    for idx, pt in selected_points:
        u, v = int(round(pt[0])), int(round(pt[1]))
        rx = (u - x_min) * zoom
        ry = (v - y_min) * zoom
        cv2.circle(zoomed, (rx, ry), max(2, zoom // 4), (0, 255, 255), -1)
        cv2.putText(
            zoomed,
            str(idx),
            (rx + zoom // 3, ry - zoom // 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(save_path), zoomed)
    print(
        f"5个编号点局部放大图已保存：{save_path} | "
        f"bbox=({x_min},{y_min})-({x_max},{y_max}), zoom={zoom}x"
    )


if __name__ == "__main__":
    indexes = [0,0,1,0,0,0,2,0,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,1,0,0,0,0]
    IMG_DIR = Path("./data2")
    VIS_SAVE_PATH = IMG_DIR / "all_centers_overlay.png"
    VIS_ZOOM_SAVE_PATH = IMG_DIR / "all_centers_zoomed.png"
    VIS_SELECTED_FIVE_PATH = IMG_DIR / "selected_5_centers.png"
    selected_indexes = [25, 26, 27, 28, 29]  # 示例：输入5个编号（0~29）

    indexes_idx = 0
    all_centers = []
    all_centers_by_index = []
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
        all_centers_by_index.append(highlight)
        if highlight is None:
            print(f"未找到高光点")
        else:
            print("图片： ", img_path,"高亮点像素坐标： ", highlight)
            all_centers.append(highlight)

    if image_size is not None:
        visualize_centers(all_centers, image_size, VIS_SAVE_PATH)
        visualize_centers_zoomed(all_centers, image_size, VIS_ZOOM_SAVE_PATH)
        visualize_selected_five_centers(
            all_centers_by_index, selected_indexes, image_size, VIS_SELECTED_FIVE_PATH
        )
    else:
        print("没有读取到有效图片，无法生成叠加可视化结果。")


# 0,0,1,0,0,0,2,0,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,1,0,0,0,0