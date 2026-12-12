"""펼친 문서를 스캔본처럼 보이게 다듬는 함수."""
import cv2


def trim_border(image, ratio=0.015):
    """가장자리에 남는 배경/테두리를 ratio만큼씩 잘라낸다."""
    h, w = image.shape[:2]
    dy, dx = int(h * ratio), int(w * ratio)
    return image[dy:h - dy, dx:w - dx]


def scan_effect(image, mode="bw"):
    """
    mode
      - "bw"   : 흑백 스캔 느낌 (적응형 이진화, 그림자에 강함)
      - "gray" : 회색조 + 대비 향상
      - "color": 원본 색 유지
    """
    if mode == "color":
        return image

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if mode == "gray":
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(gray)

    return cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 51, 15
    )
