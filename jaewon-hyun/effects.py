import cv2


def mosaic(roi, blocks=12):
    h, w = roi.shape[:2]
    small = cv2.resize(roi, (min(blocks, w), min(blocks, h)))
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)


def blur(roi):
    k = max(roi.shape[0] // 3, 1) | 1
    return cv2.GaussianBlur(roi, (k, k), 0)


def black(roi):
    return roi * 0


EFFECTS = {"m": mosaic, "b": blur, "k": black}
