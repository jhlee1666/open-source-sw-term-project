import argparse
import sys

import cv2

from effects import EFFECTS

cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)


def hide_faces(frame, effect):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
    for x, y, w, h in faces:
        frame[y:y + h, x:x + w] = effect(frame[y:y + h, x:x + w])
    return frame, len(faces)


def run_image(path, output):
    image = cv2.imread(path)
    if image is None:
        sys.exit(f"이미지를 열 수 없습니다: {path}")
    result, count = hide_faces(image, EFFECTS["m"])
    cv2.imwrite(output, result)
    print(f"얼굴 {count}개 처리 -> {output}")


def run_webcam():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        sys.exit("웹캠을 열 수 없습니다.")
    mode = "m"
    print("m: 모자이크 / b: 블러 / k: 검정 / s: 저장 / q: 종료")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        result, _ = hide_faces(frame, EFFECTS[mode])
        cv2.imshow("Face Privacy", result)
        key = chr(cv2.waitKey(1) & 0xFF)
        if key == "q":
            break
        if key in EFFECTS:
            mode = key
        if key == "s":
            cv2.imwrite("capture.png", result)
            print("capture.png 저장")
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="얼굴 자동 가림 도구")
    parser.add_argument("--image", help="처리할 이미지 경로 (없으면 웹캠)")
    parser.add_argument("--output", default="result.png", help="결과 저장 경로")
    args = parser.parse_args()
    if args.image:
        run_image(args.image, args.output)
    else:
        run_webcam()
