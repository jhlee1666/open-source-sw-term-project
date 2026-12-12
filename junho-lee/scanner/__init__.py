"""OpenCV 기반 간단한 문서 스캐너 패키지."""
import cv2
import numpy as np

from .detect import detect_edges, find_document_contour, full_image_corners, resize_to_height
from .enhance import scan_effect, trim_border
from .transform import four_point_transform, order_points

__all__ = ["scan_document", "detect_corners", "four_point_transform", "order_points", "scan_effect"]

ROTATIONS = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


def detect_corners(image):
    """
    원본 이미지에서 문서의 네 꼭짓점을 자동으로 찾는다.

    반환: (원본 좌표 기준 꼭짓점 4x2 배열 또는 None, 중간 단계 딕셔너리)
    """
    small, ratio = resize_to_height(image, 500)
    edged = detect_edges(small)
    corners = find_document_contour(edged, image=small)
    steps = {"original": small, "edges": edged}
    if corners is None:
        return None, steps
    return corners.astype("float32") * ratio, steps


def expand_corners(corners, ratio, shape):
    """사각형을 중심에서 바깥쪽으로 ratio만큼 넓힌다 (휘어서 삐져나온 부분까지 포함하려고)."""
    center = corners.mean(axis=0)
    out = center + (corners - center) * (1 + ratio)
    h, w = shape[:2]
    out[:, 0] = np.clip(out[:, 0], 0, w - 1)
    out[:, 1] = np.clip(out[:, 1], 0, h - 1)
    return out.astype("float32")


def to_bgr8(image):
    """흑백·투명(BGRA)·16비트 이미지를 8비트 3채널(BGR)로 맞춘다."""
    if image.dtype != np.uint8:
        image = cv2.normalize(image, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    return image


def validate_corners(corners, shape, min_side=10):
    """
    수동으로 지정한 네 점을 이미지 안으로 제한하고, 사각형이 되는지 확인한다.
    점이 겹치거나 한 줄에 있으면(넓이가 거의 0) 펼칠 수 없으므로 ValueError.
    """
    h, w = shape[:2]
    corners = np.asarray(corners, dtype="float32").reshape(4, 2).copy()
    corners[:, 0] = np.clip(corners[:, 0], 0, w - 1)
    corners[:, 1] = np.clip(corners[:, 1], 0, h - 1)
    quad = order_points(corners)
    sides = np.linalg.norm(quad - np.roll(quad, -1, axis=0), axis=1)
    area = cv2.contourArea(quad.reshape(-1, 1, 2))
    if sides.min() < min_side or area < min_side * min_side:
        raise ValueError("선택한 네 점이 사각형을 이루지 않습니다. 종이의 네 모서리를 서로 떨어지게 다시 지정하세요.")
    return quad


def scan_document(image, mode="bw", corners=None, rotate=0, dewarp=None):
    """
    사진 한 장을 받아 스캔 결과와 중간 단계 이미지를 돌려준다.

    corners: 원본 좌표 기준 네 꼭짓점. 주면 자동 검출을 건너뛴다(수동 모드).
    rotate : 결과를 시계 방향으로 0/90/180/270도 회전.
    dewarp : None, "edge", "text" 중 하나. 휘어진 종이 보정 방식.
    반환: (결과 이미지, steps 딕셔너리, 문서 검출 성공 여부)
          steps["notes"] 에는 보정을 건너뛴 이유 등 사용자에게 보여 줄 안내가 담긴다.
    """
    image = to_bgr8(image)
    auto_corners, steps = detect_corners(image)
    manual = corners is not None
    if manual:
        corners = validate_corners(corners, image.shape)
        found = True
    elif auto_corners is not None:
        corners, found = auto_corners, True
    else:
        corners, found = full_image_corners(image).astype("float32"), False

    # 미리보기용(축소 이미지)에 외곽선 그리기
    ratio = image.shape[0] / float(steps["original"].shape[0])
    outlined = steps["original"].copy()
    if found:
        pts = (order_points(corners) / ratio).astype(int).reshape(-1, 1, 2)
        cv2.drawContours(outlined, [pts], -1, (0, 255, 0), 3)
    else:
        # 실패를 한눈에 알 수 있게: 초록 테두리 대신 빨간 'NOT FOUND' 표시
        h, w = outlined.shape[:2]
        cv2.rectangle(outlined, (0, 0), (w - 1, h - 1), (0, 0, 255), 6)
        text, scale = "NOT FOUND", max(0.8, w / 400)
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 3)
        org = ((w - tw) // 2, (h + th) // 2)
        cv2.putText(outlined, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 8)
        cv2.putText(outlined, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 255), 3)
    steps["outline"] = outlined
    steps["found"] = found
    steps["manual"] = manual
    notes = []                        # 사용자에게 보여 줄 안내 (CLI는 출력, 웹 데모는 결과 칸에 표시)
    steps["notes"] = notes

    def flatten(pts):
        out = four_point_transform(image, pts)
        return cv2.rotate(out, ROTATIONS[rotate]) if rotate else out

    if dewarp and not found:
        notes.append("문서를 찾지 못해 휘어짐 보정을 건너뛰었습니다.")
    if dewarp and found:
        from .dewarp import dewarp as run_dewarp
        # 휘어진 부분이 잘리지 않도록 조금 넓게 펼친 뒤 보정
        flat = flatten(expand_corners(corners, 0.05, image.shape))
        warped, note = run_dewarp(flat, dewarp)
        if note:
            notes.append(note)
        if warped is flat:
            # 보정을 건너뛰었으면 넓게 펼친 여백이 남지 않도록 원래 네 점으로 다시 펼친다
            warped = flatten(corners)
        else:
            steps["before_dewarp"] = flat
    else:
        warped = flatten(corners)

    warped = trim_border(warped)
    steps["warped"] = warped          # 효과 적용 전 펼친 이미지 (OCR·검색 PDF에 사용, 결과와 크기 같음)
    result = scan_effect(warped, mode)
    return result, steps, found
