"""원근 변환(perspective transform) 관련 함수."""
import cv2
import numpy as np


def order_points(pts):
    """4개의 꼭짓점을 [좌상, 우상, 우하, 좌하] 순서로 정렬한다."""
    pts = np.asarray(pts, dtype="float32").reshape(4, 2)
    rect = np.zeros((4, 2), dtype="float32")

    s = pts.sum(axis=1)            # x + y
    rect[0] = pts[np.argmin(s)]    # 좌상: 합이 가장 작음
    rect[2] = pts[np.argmax(s)]    # 우하: 합이 가장 큼

    diff = np.diff(pts, axis=1)    # y - x
    rect[1] = pts[np.argmin(diff)] # 우상: y - x 가 가장 작음
    rect[3] = pts[np.argmax(diff)] # 좌하: y - x 가 가장 큼
    return rect


def four_point_transform(image, pts):
    """네 꼭짓점으로 둘러싸인 영역을 정면에서 본 직사각형 이미지로 펼친다."""
    rect = order_points(pts)
    tl, tr, br, bl = rect

    width = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
    height = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))

    dst = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype="float32",
    )
    M = cv2.getPerspectiveTransform(rect, dst)
    return cv2.warpPerspective(image, M, (width, height))
