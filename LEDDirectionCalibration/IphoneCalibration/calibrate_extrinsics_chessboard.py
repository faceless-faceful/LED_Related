"""
用一张棋盘格靶标图像标定相机外参。

使用流程：
  1. 把棋盘格放入相机视野，固定好，拍一张照片
  2. 用卷尺测量棋盘格角点阵列的原点世界坐标，以及行/列方向
  3. 填写下方配置，运行脚本
  4. 确认重投影误差 < 2px 后拿走棋盘格，开始拍LED图
"""
import cv2
import numpy as np
import json

# ── 配置 ─────────────────────────────────────────────────────────────────
IMAGE_PATH  = "extrinsic_scene.jpg"  # 含棋盘格的场景图

COLS, ROWS  = 10, 7      # 内角点列数、行数（和内参标定时一致）
SQUARE_M    = 0.025      # 格子边长，米（25mm = 0.025m）

# 棋盘格在世界坐标系中的位姿
# 最简单的做法：把棋盘格放平，让行方向//X轴，列方向//Y轴
# 然后测量 (0,0) 角点（左上角内角点）的世界坐标
ORIGIN_WORLD = np.array([0.50, 0.20, 0.0])   # 米，根据你的实际测量填写

# 棋盘格的行方向和列方向在世界坐标系中的单位向量
# 如果棋盘格水平放置且对齐坐标轴，直接用默认值
# 如果有旋转，改成你测量的实际方向
ROW_DIR_WORLD = np.array([1.0, 0.0, 0.0])    # 行方向（列增加的方向）
COL_DIR_WORLD = np.array([0.0, 1.0, 0.0])    # 列方向（行增加的方向）
# ─────────────────────────────────────────────────────────────────────────


def build_world_points(origin, row_dir, col_dir, cols, rows, square_m):
    """
    根据棋盘格原点和方向，计算所有内角点的世界坐标。
    findChessboardCorners 返回角点顺序：逐行从左到右，从上到下。
    即 (col=0,row=0), (col=1,row=0), ..., (col=C-1,row=R-1)
    """
    pts = []
    for r in range(rows):
        for c in range(cols):
            p = origin + c * square_m * row_dir + r * square_m * col_dir
            pts.append(p)
    return np.array(pts, dtype=np.float64)


def calibrate_extrinsics():
    # 加载内参
    with open("intrinsics.json") as f:
        intr = json.load(f)
    K    = np.array(intr["K"])
    dist = np.array(intr["dist"])

    # 读取图像
    img  = cv2.imread(IMAGE_PATH)
    if img is None:
        raise FileNotFoundError(f"找不到图像: {IMAGE_PATH}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 自动检测棋盘格角点（亚像素精度）
    ret, corners = cv2.findChessboardCorners(
        gray, (COLS, ROWS),
        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
    )
    if not ret:
        raise RuntimeError("未检测到棋盘格，检查图像和 COLS/ROWS 配置")

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    corners  = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
    pts_2d   = corners.reshape(-1, 2)

    # 建立对应的世界坐标点
    pts_3d = build_world_points(
        ORIGIN_WORLD, ROW_DIR_WORLD, COL_DIR_WORLD, COLS, ROWS, SQUARE_M
    )

    print(f"角点数量: {len(pts_3d)}  （{COLS}×{ROWS} = {COLS*ROWS} 个）")

    # solvePnP 求解外参
    success, rvec, tvec = cv2.solvePnP(
        pts_3d, pts_2d, K, dist,
        flags=cv2.SOLVEPNP_ITERATIVE
    )
    if not success:
        raise RuntimeError("solvePnP 失败")

    # 精化（可选，用所有角点做非线性优化，通常能再降低误差）
    rvec, tvec = cv2.solvePnPRefineLM(pts_3d, pts_2d, K, dist, rvec, tvec)

    R, _ = cv2.Rodrigues(rvec)

    # 重投影误差
    projected, _ = cv2.projectPoints(pts_3d, rvec, tvec, K, dist)
    errors = np.linalg.norm(pts_2d - projected.reshape(-1, 2), axis=1)
    print(f"重投影误差: 均值={errors.mean():.3f}px  最大={errors.max():.3f}px")
    if errors.mean() > 2.0:
        print("  ⚠ 误差偏大，请检查：")
        print("    - ORIGIN_WORLD 是否测量准确")
        print("    - ROW_DIR/COL_DIR 是否与实际方向一致")
        print("    - COLS/ROWS 是否与棋盘格一致")
    else:
        print("  ✓ 外参标定合格")

    # 可视化验证（把投影点画在图上，和检测到的角点对比）
    vis = img.copy()
    cv2.drawChessboardCorners(vis, (COLS, ROWS), corners, True)
    for pt in projected.reshape(-1, 2):
        cv2.circle(vis, (int(pt[0]), int(pt[1])), 6, (0, 0, 255), 2)
    scale = min(1920 / vis.shape[1], 1080 / vis.shape[0])
    cv2.imshow("绿圈=检测角点  红圈=重投影点（两者应重合）",
               cv2.resize(vis, None, fx=scale, fy=scale))
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    # 导出
    R_cam_to_world  = R.T
    camera_pos_world = (-R.T @ tvec).ravel()
    print(f"相机光心世界坐标: {camera_pos_world}")

    result = {
        "R_world_to_cam":  R.tolist(),
        "R_cam_to_world":  R_cam_to_world.tolist(),
        "t_world_to_cam":  tvec.ravel().tolist(),
        "camera_pos_world": camera_pos_world.tolist(),
        "reprojection_error_mean_px": float(errors.mean()),
        "reprojection_error_max_px":  float(errors.max())
    }
    with open("extrinsics.json", "w") as f:
        json.dump(result, f, indent=2)
    print("外参已保存到 extrinsics.json")


if __name__ == "__main__":
    calibrate_extrinsics()