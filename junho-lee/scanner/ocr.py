"""EasyOCR을 이용한 텍스트 추출."""
import cv2

_reader = None


def get_reader(langs=("ko", "en"), gpu=False):
    """EasyOCR Reader는 만들 때 모델을 불러오므로 한 번만 만들어 재사용한다."""
    global _reader
    if _reader is None:
        import easyocr  # 설치가 무거워서 OCR을 쓸 때만 불러옴
        _reader = easyocr.Reader(list(langs), gpu=gpu, verbose=False)
    return _reader


def prepare_for_ocr(image, target_width=1600):
    """
    OCR 전처리: 회색조 + 대비 향상 + 너비를 target_width로 맞춤.
    이진화(흑백)된 이미지보다 회색조가 인식률이 높고,
    작은 이미지는 키워 주는 편이 글자를 더 잘 읽는다.
    반환: (전처리된 이미지, 배율)
    """
    if image.ndim == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    image = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(image)
    s = target_width / image.shape[1]
    interp = cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA
    return cv2.resize(image, None, fx=s, fy=s, interpolation=interp), s


def ocr_boxes(image, min_conf=0.3):
    """
    글자 상자 목록을 돌려준다. 좌표는 입력 image 기준.
    반환: [(네 꼭짓점 [(x,y)...], 텍스트, 신뢰도), ...]
    """
    prepared, s = prepare_for_ocr(image)
    out = []
    for box, text, conf in get_reader().readtext(prepared):
        if conf >= min_conf and text.strip():
            out.append(([(float(x) / s, float(y) / s) for x, y in box], text, float(conf)))
    return out


def group_lines(boxes, tol=0.6):
    """글자 상자들을 y좌표 기준으로 줄 단위로 묶고, 각 줄은 x좌표 순으로 정렬."""
    items = []
    for box, text, _ in boxes:
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        items.append({"text": text, "x": min(xs), "cy": sum(ys) / 4, "h": max(ys) - min(ys)})
    items.sort(key=lambda b: b["cy"])

    lines = []
    for b in items:
        if lines and abs(b["cy"] - lines[-1][-1]["cy"]) < b["h"] * tol:
            lines[-1].append(b)
        else:
            lines.append([b])
    return [" ".join(x["text"] for x in sorted(line, key=lambda x: x["x"])) for line in lines]


def extract_text(image, min_conf=0.3):
    """
    펼친 문서 이미지에서 텍스트를 뽑아 줄 단위 문자열로 돌려준다.
    (스캔 효과를 적용하기 전의 이미지를 넣는 것이 가장 좋다)
    """
    return "\n".join(group_lines(ocr_boxes(image, min_conf)))
