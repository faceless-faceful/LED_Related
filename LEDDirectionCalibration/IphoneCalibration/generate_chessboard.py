import cv2
import numpy as np

COLS, ROWS = 10, 7          # 内角点数（格数-1）
SQUARE_MM  = 25             # 每格边长，毫米

img_w = (COLS + 1) * SQUARE_MM * 4   # 4px per mm → 打印300dpi
img_h = (ROWS + 1) * SQUARE_MM * 4

board = np.zeros((img_h, img_w), dtype=np.uint8)
for r in range(ROWS + 1):
    for c in range(COLS + 1):
        if (r + c) % 2 == 0:
            y1 = r * SQUARE_MM * 4
            x1 = c * SQUARE_MM * 4
            board[y1:y1+SQUARE_MM*4, x1:x1+SQUARE_MM*4] = 255

cv2.imwrite("chessboard.png", board)
print("保存成功，请打印 chessboard.png")