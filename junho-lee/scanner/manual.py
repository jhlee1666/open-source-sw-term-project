"""자동 검출이 실패했을 때 사용자가 네 모서리를 직접 고르는 기능."""
import cv2
import numpy as np

WINDOW = "Click 4 corners  |  Enter: OK   R: reset   Esc: cancel"


def parse_corners(text):
    """
    네 모서리 좌표 문자열을 4x2 배열로 바꾼다.
    'x1,y1 x2,y2 x3,y3 x4,y4' 형식이 기본이고, 쉼표 뒤 공백 등 구분자는 자유롭게 허용.
    """
    import re
    nums = re.findall(r"-?\d+(?:\.\d+)?", text)
    if len(nums) != 8:
        raise ValueError("모서리는 'x1,y1 x2,y2 x3,y3 x4,y4' 형식으로 4개(숫자 8개)를 입력하세요.")
    return np.array(nums, dtype="float32").reshape(4, 2)


def select_corners(image, max_size=900):
    """
    창을 띄워 사용자가 마우스로 네 모서리를 클릭하게 한다.
    순서는 상관없음(자동 정렬). 취소하면 None.
    """
    scale = min(1.0, max_size / max(image.shape[:2]))
    view = cv2.resize(image, None, fx=scale, fy=scale)
    points = []

    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN and len(points) < 4:
            points.append((x, y))

    try:
        cv2.namedWindow(WINDOW)
    except cv2.error:
        # EasyOCR 설치 시 함께 깔리는 opencv-python-headless 에는 창 기능이 없음
        raise RuntimeError(
            "OpenCV 창 기능을 쓸 수 없습니다 (opencv-python-headless 가 설치된 상태).\n"
            "  pip uninstall -y opencv-python-headless opencv-python\n"
            "  pip install opencv-python\n"
            "을 실행한 뒤 다시 시도하거나, --corners 옵션으로 좌표를 직접 입력하세요.")
    cv2.setMouseCallback(WINDOW, on_mouse)

    while True:
        canvas = view.copy()
        for i, p in enumerate(points):
            cv2.circle(canvas, p, 6, (0, 0, 255), -1)
            cv2.putText(canvas, str(i + 1), (p[0] + 8, p[1] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        if len(points) >= 2:
            closed = len(points) == 4
            cv2.polylines(canvas, [np.array(points)], closed, (0, 255, 0), 2)
        cv2.imshow(WINDOW, canvas)

        key = cv2.waitKey(20) & 0xFF
        try:
            closed_by_x = cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1
        except cv2.error:
            closed_by_x = True
        if closed_by_x:                             # 창의 X 버튼으로 닫으면 취소로 처리
            cv2.destroyAllWindows()
            return None
        if key in (13, 10) and len(points) == 4:   # Enter
            break
        if key in (ord("r"), ord("R")):
            points.clear()
        if key == 27:                               # Esc
            cv2.destroyWindow(WINDOW)
            return None

    cv2.destroyWindow(WINDOW)
    return np.array(points, dtype="float32") / scale
