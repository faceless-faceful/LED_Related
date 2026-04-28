import cv2
import numpy as np
from pathlib import Path

def find_highlight_center(image_path):
    """
    逐个标识图像中所有的高亮区域，需要人眼判断哪一块是光源本身，排除反射造成的高光区域
    """
    img = cv2.imread(str(image_path))
    scale = 0.5  # 缩小一半
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    print("gray shape:", gray.shape)

    img_small = cv2.resize(img, None, fx=scale, fy=scale)
    cv2.imshow("img", img_small)
    cv2.waitKey(0)
    gray_small = cv2.resize(gray, None, fx=scale, fy=scale)
    cv2.imshow("gray", gray_small)
    cv2.waitKey(0)

    # 对亮度做阈值，只保留极亮区域（高光）
    _, thresh = cv2.threshold(gray, 235, 255, cv2.THRESH_BINARY)

    thresh_small = cv2.resize(thresh, None, fx=scale, fy=scale)
    cv2.imshow("thresh", thresh_small)
    cv2.waitKey(0)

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

    # 逐个打印所有高亮区域以确定光源位置
    id = 0
    for contour in contours:
        img_vis_every = img.copy()
        cv2.drawContours(
            img_vis_every,
            [contour],        # 注意要放在 list 里
            -1,               # 画所有点
            (0, 0, 255),      # 红色（BGR）
            2                 # 线宽
        )
        img_vis_every_small = cv2.resize(img_vis_every, None, fx=scale, fy=scale)
        cv2.imshow(f"highlight contour number: {id}", img_vis_every_small)
        cv2.waitKey(0)
        id += 1

    cv2.destroyAllWindows()


if __name__ == "__main__":
    IMG_DIR = Path("./data2")

    for img_path in IMG_DIR.glob("output_00_*.png"):
        print(f"IMAGE: {img_path}")
        if not img_path.exists():
            print(f"图像不存在，跳过")

        highlight = find_highlight_center(img_path)
        if highlight is None:
            print(f"未找到高光点")