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


def find_document_contour(edged, min_area_ratio=0.1):
    """엣지 이미지에서 가장 큰 사각형 윤곽선을 찾는다. 못 찾으면 None."""
    contours, _ = cv2.findContours(edged, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]
    min_area = edged.shape[0] * edged.shape[1] * min_area_ratio

    for c in contours:
        if cv2.contourArea(c) < min_area:
            break
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            return approx.reshape(4, 2)
    return None


def full_image_corners(image):
    """문서를 못 찾았을 때 쓸 이미지 전체의 네 꼭짓점."""
    h, w = image.shape[:2]
    return np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
