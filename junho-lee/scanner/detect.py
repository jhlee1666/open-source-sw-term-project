"""사진에서 문서(종이)의 외곽선을 찾는 함수."""
import cv2
import numpy as np


def resize_to_height(image, height=500):
    """처리 속도를 위해 높이를 맞춰 축소하고, 원본 대비 비율을 함께 돌려준다."""
    ratio = image.shape[0] / float(height)
    width = int(image.shape[1] / ratio)
    return cv2.resize(image, (width, height)), ratio


def detect_edges(image):
    """흑백 변환 → 블러 → Canny 엣지 검출."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 75, 200)
    # 끊어진 엣지를 이어 주기 위해 살짝 팽창
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    return cv2.dilate(edged, kernel, iterations=1)


def _edge_fit(contour, quad, tol=0.03):
    """윤곽선 점들 중 사각형 테두리 근처(평균 변 길이의 tol 이내)에 있는 비율."""
    quad = quad.reshape(-1, 1, 2).astype(np.float32)
    limit = tol * cv2.arcLength(quad, True) / 4
    pts = contour.reshape(-1, 2)[::2]
    near = sum(abs(cv2.pointPolygonTest(quad, (float(x), float(y)), True)) < limit for x, y in pts)
    return near / max(1, len(pts))


def _looks_like_paper(image, quad, min_val=150, max_sat=60):
    """사각형 안쪽이 종이처럼 밝고 색이 옅은지 (흰 종이: 밝기↑, 채도↓)."""
    mask = np.zeros(image.shape[:2], np.uint8)
    cv2.drawContours(mask, [quad.reshape(-1, 1, 2).astype(np.int32)], -1, 255, -1)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    sat, val = hsv[..., 1][mask > 0].mean(), hsv[..., 2][mask > 0].mean()
    return val >= min_val and sat <= max_sat


def find_document_contour(edged, min_area_ratio=0.1, min_fit=0.5, image=None, small_area_ratio=0.03):
    """
    엣지 이미지에서 문서(사각형)의 네 꼭짓점을 찾는다. 못 찾으면 None.

    1단계: 면적이 큰 윤곽선을 다각형 근사해서 꼭짓점이 4개인 것을 고른다.
    2단계(보완): 테두리가 끊긴 선이거나(면적이 0에 가까움) 모서리가 둥근 경우
            (펼친 책 등) 1단계에서 놓치므로, 윤곽선의 볼록 껍질(convex hull)
            면적으로 다시 고르고, 근사 허용치를 조금씩 늘려 사각형으로 만든다.
            단, 물건이 뒤엉킨 사진에서 엉뚱한 덩어리를 문서로 착각하지 않도록,
            윤곽선 점의 절반 이상이 사각형 테두리를 따라 있을 때만 인정한다.
    """
    contours, _ = cv2.findContours(edged, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    min_area = edged.shape[0] * edged.shape[1] * min_area_ratio

    small_area = edged.shape[0] * edged.shape[1] * small_area_ratio
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
        area = cv2.contourArea(c)
        if area < (small_area if image is not None else min_area):
            break
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) != 4:
            continue
        if area >= min_area or _looks_like_paper(image, approx):
            return approx.reshape(4, 2)

    candidates = sorted(contours, key=lambda c: cv2.contourArea(cv2.convexHull(c)), reverse=True)
    for c in candidates[:5]:
        hull = cv2.convexHull(c)
        if cv2.contourArea(hull) < min_area:
            break
        peri = cv2.arcLength(hull, True)
        for eps in np.arange(0.02, 0.105, 0.01):
            approx = cv2.approxPolyDP(hull, eps * peri, True)
            if len(approx) == 4 and cv2.isContourConvex(approx):
                if _edge_fit(c, approx) >= min_fit:
                    return approx.reshape(4, 2)
                break
            if len(approx) < 4:
                break
    return None


def full_image_corners(image):
    """문서를 못 찾았을 때 쓸 이미지 전체의 네 꼭짓점."""
    h, w = image.shape[:2]
    return np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
