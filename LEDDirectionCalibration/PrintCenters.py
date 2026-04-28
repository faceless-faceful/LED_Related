import cv2
import numpy as np
from pathlib import Path
import json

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
    # print("gray shape:", gray.shape)

    # img_small = cv2.resize(img, None, fx=scale, fy=scale)
    # cv2.imshow("img", img_small)
    # cv2.waitKey(0)
    # gray_small = cv2.resize(gray, None, fx=scale, fy=scale)
    # cv2.imshow("gray", gray_small)
    # cv2.waitKey(0)

    # 对亮度做阈值，只保留极亮区域（高光）
    _, thresh = cv2.threshold(gray, 235, 255, cv2.THRESH_BINARY)

    # thresh_small = cv2.resize(thresh, None, fx=scale, fy=scale)
    # cv2.imshow("thresh", thresh_small)
    # cv2.waitKey(0)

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
        # print("tuple元素类型： ", type(contours[1]), "tuple元素大小： ", len(contours[1]))

    # # 逐个打印所有高亮区域以确定光源位置
    # for contour in contours:
    #     img_vis_every = img.copy()
    #     cv2.drawContours(
    #         img_vis_every,
    #         [contour],        # 注意要放在 list 里
    #         -1,               # 画所有点
    #         (0, 0, 255),      # 红色（BGR）
    #         2                 # 线宽
    #     )
    #     img_vis_every_small = cv2.resize(img_vis_every, None, fx=scale, fy=scale)
    #     cv2.imshow("highlight contour", img_vis_every_small)
    #     cv2.waitKey(0)


    # largest = max(contours, key=cv2.contourArea)
    # print("largest类型： ", type(largest), "largest大小： ", len(largest))
    # # print("tuple[0]: ", contours[1])
    # # print("largest: ", largest)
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

    M = cv2.moments(light)
    if M["m00"] == 0:
        return None

    u = M["m10"] / M["m00"]  # 像素x
    v = M["m01"] / M["m00"]  # 像素y
    return np.array([u, v])


if __name__ == "__main__":
    indexes = [0,0,1,0,0,0,2,0,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,1,0,0,0,0]
    IMG_DIR = Path("./data2")

    indexes_idx = 0
    for img_path in IMG_DIR.glob("output_00_*.png"):
        if not img_path.exists():
            print(f"图像不存在，跳过")
        
        img_idx = indexes[indexes_idx]
        highlight = highlight_center(img_path, img_idx)
        indexes_idx += 1
        if highlight is None:
            print(f"未找到高光点")
        else:
            print("图片： ", img_path,"高亮点像素坐标： ", highlight)


# 0,0,1,0,0,0,2,0,0,0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,1,0,0,0,0