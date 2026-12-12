"""원근 변환(perspective transform) 관련 함수."""
import cv2
import numpy as np


def order_points(pts):
    """
    4개의 꼭짓점을 [좌상, 우상, 우하, 좌하] 순서(시계 방향)로 정렬한다.

    x+y / y-x 의 최솟값·최댓값으로 고르는 흔한 방법은, 종이가 45° 가까이
    기울어 있으면 같은 점이 두 번 뽑혀 사각형이 선으로 찌그러진다.
    그래서 중심점 기준 각도로 시계 방향 정렬한 뒤, x+y 가 가장 작은 점을
    시작점(좌상)으로 돌려 맞춘다. 네 점이 항상 서로 다르게 정렬된다.
    """
    pts = np.asarray(pts, dtype="float32").reshape(4, 2)
    center = pts.mean(axis=0)
    angles = np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0])
    pts = pts[np.argsort(angles)]          # 이미지 좌표(y 아래)에서 시계 방향
    start = int(np.argmin(pts.sum(axis=1)))
    return np.roll(pts, -start, axis=0)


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
