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


def _straighten_horizontal(image, min_keep=0.8):
    """
    좌우 테두리를 일직선으로 펴는 1회 보정. 찾은 테두리를 믿을 수 없으면 None.

    종이에 그림자가 진하게 지면 이진화가 그늘진 부분을 배경으로 잘못 잡아
    테두리가 종이 안쪽에 그려지고(폭이 크게 줄어듦), 다항식이 튀어 좌우가
    뒤바뀐 행이 생기기도 한다. 그대로 펴면 글자가 잘리거나 뒤집히므로,
    펼칠 폭이 원래 폭의 min_keep 미만이거나 좌우가 뒤바뀐 행이 있으면 펴지 않는다.
    (정상이면 종이가 폭의 90% 이상을 차지한다. 문서를 5% 넓혀서 펼치기 때문)
    """
    edges = _fit_edges(_paper_mask(image))
    if edges is None:
        return None
    left, right = edges
    h, w = image.shape[:2]
    widths = right - left
    out_w = int(np.median(widths))
    if out_w < 10 or widths.min() <= 0 or out_w < w * min_keep:
        return None

    u = (np.arange(out_w, dtype=np.float32) + 0.5) / out_w          # 0~1
    map_x = (left[:, None] + u[None, :] * widths[:, None]).astype(np.float32)
    map_y = np.repeat(np.arange(h, dtype=np.float32)[:, None], out_w, axis=1)
    return cv2.remap(image, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def dewarp_edges(image, min_keep=0.8):
    """
    가로 방향, 세로 방향 순서로 테두리를 펴서 종이를 반듯한 직사각형으로 만든다.
    반환: (결과 이미지, 성공 여부). 어느 한 방향이라도 테두리를 믿을 수 없으면
    한쪽만 펴서 어긋나지 않도록 (원본, False)를 돌려준다.
    min_keep: 펼친 폭이 원래 폭의 이 비율보다 작으면 실패로 본다 (0이면 폭 검사 안 함).
    """
    out = _straighten_horizontal(image, min_keep)
    if out is None:
        return image, False
    out = _straighten_horizontal(cv2.rotate(out, cv2.ROTATE_90_CLOCKWISE), min_keep)
    if out is None:
        return image, False
    return cv2.rotate(out, cv2.ROTATE_90_COUNTERCLOCKWISE), True


# ---------------------------------------------------------------- text 방식

def _temp_root():
    """
    page-dewarp 는 내부에서 cv2.imread 로 파일을 읽는데, 윈도우에서 경로에 한글이
    있으면 실패한다. 사용자 이름이 한글이면 기본 임시 폴더 경로에도 한글이 들어가므로,
    그럴 때는 영문 경로인 공용 폴더(C:\\Users\\Public)를 사용한다.
    """
    root = tempfile.gettempdir()
    if os.name == "nt" and not root.isascii():
        public = os.environ.get("PUBLIC", r"C:\Users\Public")
        if public.isascii() and os.path.isdir(public):
            return public
    return root


def dewarp_text(image):
    """
    page-dewarp 라이브러리로 글자 줄 기반 곡면 보정.
    반환: (보정된 이미지, 성공 여부). 글자 줄을 못 찾는 등 실패하면 (원본, False).

    주의: 이 방식은 글자 줄이 '가로'여야 하므로, 글자가 누워 있으면
    회전한 다음에 적용해야 한다.
    """
    from page_dewarp.image import WarpedImage
    from page_dewarp.options import Config, cfg

    from .io import imread, imwrite

    settings = {"NO_BINARY": 1, "PAGE_MARGIN_X": 0, "PAGE_MARGIN_Y": 0, "DEBUG_LEVEL": 0}
    with tempfile.TemporaryDirectory(dir=_temp_root()) as tmp:
        settings["OUTPUT_DIR"] = tmp
        for k, v in settings.items():           # 라이브러리 내부가 전역 설정(cfg)을 씀
            setattr(cfg, k, v)
        src = os.path.join(tmp, "page.png")
        imwrite(src, image)
        try:
            with contextlib.redirect_stdout(io.StringIO()):   # 진행 로그 숨김
                warped = WarpedImage(src, Config(**settings))
        except Exception:
            return image, False
        if not getattr(warped, "written", False):
            return image, False
        result = imread(warped.outfile)
    if result is None:
        return image, False
    return result, True


def dewarp(image, method="edge"):
    """
    휘어짐 보정. 반환: (결과 이미지, 안내 문구 또는 None)
    보정을 건너뛴 경우 안내 문구를 돌려주어 CLI·웹 데모가 사용자에게 보여 줄 수 있게 한다.
    """
    if method == "edge":
        out, ok = dewarp_edges(image)
        if not ok:
            return image, ("종이 테두리를 확실히 찾지 못해 edge 보정을 건너뛰었습니다. "
                           "(그림자가 진하거나 배경이 종이와 비슷한 밝기일 때 생깁니다)")
        return out, None
    if method == "text":
        result, ok = dewarp_text(image)
        note = None if ok else ("글자 줄을 찾지 못해 text 보정을 건너뛰었습니다. "
                                "글자가 가로로 놓이도록 회전을 지정했는지 확인하세요.")
        # 곡면 보정 결과 주변에 남는 배경은 테두리 보정으로 잘라낸다 (테두리를 못 찾으면 그대로 둠).
        # page-dewarp 결과는 펼친 책 바깥쪽이 넓게 번진 채 나오기도 해 폭이 크게 줄어드는 게
        # 정상이므로 폭 검사는 하지 않고, 좌우가 뒤바뀐 행만 막는다.
        out, _ = dewarp_edges(result, min_keep=0)
        return out, note
    raise ValueError(f"알 수 없는 보정 방식: {method}")
