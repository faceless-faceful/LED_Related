import cv2
import numpy as np
import glob
import json
from pathlib import Path

# ── 配置 ──────────────────────────────────────────────
IMAGE_DIR   = Path("./chessboard_images")   # 棋盘格图片目录
COLS, ROWS  = 10, 7                          # 内角点数（与你打印的一致）
SQUARE_MM   = 25.0                           # 每格真实边长，毫米
# ──────────────────────────────────────────────────────

def calibrate_intrinsics():
    # 构建世界坐标中的角点（Z=0平面）
    objp = np.zeros((ROWS * COLS, 3), np.float32)
    objp[:, :2] = np.mgrid[0:COLS, 0:ROWS].T.reshape(-1, 2) * SQUARE_MM

    objpoints = []   # 3D点（世界坐标）
    imgpoints = []   # 2D点（图像像素）

    image_files = sorted(IMAGE_DIR.glob("*.jpg")) + \
                  sorted(IMAGE_DIR.glob("*.JPG")) + \
                  sorted(IMAGE_DIR.glob("*.png"))

    if not image_files:
        raise FileNotFoundError(f"在 {IMAGE_DIR} 中没有找到图片")

    image_size = None
    success_count = 0

    for img_path in image_files:
        img  = cv2.imread(str(img_path))
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        if image_size is None:
            image_size = (gray.shape[1], gray.shape[0])  # (W, H)

        # 检测棋盘格角点
        ret, corners = cv2.findChessboardCorners(
            gray, (COLS, ROWS),
            cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
        )

        if ret:
            # 亚像素精度优化
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners_refined = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)

            objpoints.append(objp)
            imgpoints.append(corners_refined)
            success_count += 1
            print(f"  ✓ {img_path.name}")
        else:
            print(f"  ✗ {img_path.name}（未检测到角点）")

    print(f"\n成功: {success_count}/{len(image_files)} 张")

    if success_count < 10:
        raise ValueError("有效图片不足10张，请补拍")

    # 执行标定
    print("正在标定...")
    ret, K, dist, rvecs, tvecs = cv2.calibrateCamera(
        objpoints, imgpoints, image_size, None, None
    )

    # 计算重投影误差（越小越好，目标 < 1.0 px）
    total_error = 0
    for i in range(len(objpoints)):
        projected, _ = cv2.projectPoints(objpoints[i], rvecs[i], tvecs[i], K, dist)
        error = cv2.norm(imgpoints[i], projected, cv2.NORM_L2) / len(projected)
        total_error += error
    mean_error = total_error / len(objpoints)

    print(f"\n重投影误差: {mean_error:.4f} px", end=" ")
    print("✓ 合格" if mean_error < 1.0 else "✗ 偏大，建议重拍")

    print(f"\n内参矩阵 K:\n{K}")
    print(f"\n畸变系数 dist:\n{dist.ravel()}")

    # 保存结果
    result = {
        "image_size": list(image_size),
        "K": K.tolist(),
        "dist": dist.ravel().tolist(),
        "reprojection_error_px": float(mean_error)
    }
    with open("intrinsics.json", "w") as f:
        json.dump(result, f, indent=2)

    print("\n内参已保存到 intrinsics.json")
    return K, dist

if __name__ == "__main__":
    calibrate_intrinsics()