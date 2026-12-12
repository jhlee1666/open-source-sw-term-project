"""
휘어진 종이 보정(dewarp).

원근 변환은 종이가 평평하다고 가정하므로, 종이가 말리거나 휘어 있으면
가장자리가 활처럼 휜 채로 남는다. 이를 두 가지 방식으로 보정한다.

- "edge": 종이 테두리 기반 (직접 구현)
    펼친 이미지에서 종이 영역을 찾고, 줄(행)마다 좌우 테두리 위치를 구해
    다항식으로 매끄럽게 만든 뒤, 테두리가 일직선이 되도록 cv2.remap 으로 늘인다.
    같은 작업을 세로 방향(위·아래 테두리)에도 한 번 더 한다.
    가장자리가 휜 영수증·전단지에 효과적이고 빠르다.

- "text": 글자 줄 기반 곡면 추정 (page-dewarp 라이브러리)
    글자 줄들을 찾아 종이를 3차 곡면으로 모델링하고, 글자 줄이 곧게 펴지도록
    곡면 파라미터를 최적화해서 평평하게 다시 그린다. 글자가 많은 문서에 적합.
"""
import contextlib
import io
import os
import tempfile

import cv2
import numpy as np


# ---------------------------------------------------------------- edge 방식

def _paper_mask(image):
    """밝은 종이 영역 마스크 (가장 큰 덩어리 하나만)."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    blur = cv2.GaussianBlur(gray, (0, 0), 7)
    _, mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    k = max(5, (min(mask.shape) // 40) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n <= 1:
        return mask
    biggest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return np.where(labels == biggest, 255, 0).astype(np.uint8)


def _fit_edges(mask, degree=3, min_fill=0.3):
    """행마다 마스크의 왼쪽/오른쪽 끝을 찾고 다항식으로 매끄럽게 만든다."""
    h, w = mask.shape
    filled = mask > 0
    counts = filled.sum(axis=1)
    rows = np.where(counts > w * min_fill)[0]
    if len(rows) < h * 0.5:
        return None                                    # 종이를 제대로 못 찾음

    left = np.argmax(filled[rows], axis=1)
    right = w - 1 - np.argmax(filled[rows, ::-1], axis=1)

    y = np.arange(h)
    lfit = np.polyval(np.polyfit(rows, left, degree), y)
    rfit = np.polyval(np.polyfit(rows, right, degree), y)
    return np.clip(lfit, 0, w - 1), np.clip(rfit, 0, w - 1)


def _straighten_horizontal(image):
    """좌우 테두리를 일직선으로 펴는 1회 보정."""
    edges = _fit_edges(_paper_mask(image))
    if edges is None:
        return image
    left, right = edges
    h = image.shape[0]
    out_w = int(np.median(right - left))
    if out_w < 10:
        return image

    u = (np.arange(out_w, dtype=np.float32) + 0.5) / out_w          # 0~1
    map_x = (left[:, None] + u[None, :] * (right - left)[:, None]).astype(np.float32)
    map_y = np.repeat(np.arange(h, dtype=np.float32)[:, None], out_w, axis=1)
    return cv2.remap(image, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def dewarp_edges(image):
    """가로 방향, 세로 방향 순서로 테두리를 펴서 종이를 반듯한 직사각형으로 만든다."""
    out = _straighten_horizontal(image)
    out = cv2.rotate(out, cv2.ROTATE_90_CLOCKWISE)
    out = _straighten_horizontal(out)
    return cv2.rotate(out, cv2.ROTATE_90_COUNTERCLOCKWISE)


# ---------------------------------------------------------------- text 방식

def dewarp_text(image):
    """
    page-dewarp 라이브러리로 글자 줄 기반 곡면 보정.
    글자 줄이 거의 안 보이는 등 실패하면 원본을 그대로 돌려준다.

    주의: 이 방식은 글자 줄이 '가로'여야 하므로, 글자가 누워 있으면
    회전한 다음에 적용해야 한다.
    """
    from page_dewarp.image import WarpedImage
    from page_dewarp.options import Config, cfg

    settings = {"NO_BINARY": 1, "PAGE_MARGIN_X": 0, "PAGE_MARGIN_Y": 0, "DEBUG_LEVEL": 0}
    with tempfile.TemporaryDirectory() as tmp:
        settings["OUTPUT_DIR"] = tmp
        for k, v in settings.items():           # 라이브러리 내부가 전역 설정(cfg)을 씀
            setattr(cfg, k, v)
        src = os.path.join(tmp, "page.png")
        cv2.imwrite(src, image)
        try:
            with contextlib.redirect_stdout(io.StringIO()):   # 진행 로그 숨김
                warped = WarpedImage(src, Config(**settings))
        except Exception:
            return image
        if not getattr(warped, "written", False):
            return image
        result = cv2.imread(warped.outfile)
    return result if result is not None else image


def dewarp(image, method="edge"):
    if method == "edge":
        return dewarp_edges(image)
    if method == "text":
        # 곡면 보정 결과 주변에 남는 배경은 테두리 보정으로 잘라낸다
        return dewarp_edges(dewarp_text(image))
    raise ValueError(f"알 수 없는 보정 방식: {method}")
