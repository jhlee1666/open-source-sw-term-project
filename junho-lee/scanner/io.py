"""
이미지 읽기/저장.

cv2.imread / cv2.imwrite 는 윈도우에서 경로에 한글이 있으면 실패하므로,
파일을 바이트로 읽고 쓴 뒤 imdecode / imencode 로 변환한다.
아이폰 사진(.heic)은 pillow-heif 가 설치되어 있으면 읽을 수 있다.
"""
import os

import cv2
import numpy as np

HEIC_EXTS = (".heic", ".heif")


def _read_heic(path):
    try:
        import pillow_heif
        from PIL import Image
    except ImportError:
        raise RuntimeError("HEIC 파일을 읽으려면 'pip install pillow-heif' 를 먼저 실행하세요. "
                           "(또는 사진을 jpg로 변환)")
    pillow_heif.register_heif_opener()
    try:
        rgb = np.array(Image.open(path).convert("RGB"))
    except Exception:                       # 손상된 heic 파일
        return None
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def imread(path):
    """한글 경로도 읽을 수 있는 cv2.imread. 실패하면 None."""
    if not os.path.isfile(path):
        return None
    if path.lower().endswith(HEIC_EXTS):
        return _read_heic(path)
    try:
        data = np.fromfile(path, dtype=np.uint8)
    except OSError:                         # 권한 없음, 다른 프로그램이 사용 중 등
        return None
    if data.size == 0:                      # 0바이트(깨진) 파일
        return None
    try:
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    except cv2.error:
        return None


def imwrite(path, image, params=None):
    """한글 경로에도 저장할 수 있는 cv2.imwrite. 확장자로 형식을 정한다."""
    ext = os.path.splitext(path)[1] or ".png"
    try:
        ok, buf = cv2.imencode(ext, image, params or [])
    except cv2.error:
        raise RuntimeError(f"지원하지 않는 저장 형식입니다: {ext} (.png 또는 .jpg 로 지정하세요)")
    if not ok:
        raise RuntimeError(f"이미지 저장 실패: {path}")
    try:
        buf.tofile(path)
    except OSError as e:
        raise RuntimeError(f"파일을 저장할 수 없습니다: {path} ({e.strerror})")
    return True
