"""
문서 스캐너 실행 스크립트

사용 예:
    python scan.py -i samples/receipt.jpg                     # 자동 스캔
    python scan.py -i samples/receipt.jpg -r 90 --demo        # 회전 + 단계별 비교 이미지
    python scan.py -i samples/receipt.jpg -r 90 --dewarp edge # 휘어진 종이 보정
    python scan.py -i samples/book.jpg -r 270 --manual        # 모서리 직접 클릭
    python scan.py -i samples/receipt.jpg --ocr               # 텍스트 추출(.txt)
    python scan.py -i samples -o output/all --pdf output/all.pdf   # 폴더 전체를 PDF 하나로
    python scan.py -i samples/receipt.jpg -r 90 --pdf output/receipt.pdf --searchable
                                                              # 글자 검색되는 PDF

처리하지 못한 사진이 하나라도 있으면 종료 코드 1로 끝난다.
"""
import argparse
import os
import sys
from collections import Counter

import cv2
import numpy as np

from scanner import scan_document
from scanner.io import imread, imwrite
from scanner.manual import parse_corners, select_corners

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff", ".heic", ".heif")
CANCELLED = object()        # 수동 모드에서 사용자가 취소함 (실패로 세지 않음)


def make_demo_image(steps, result, height=400):
    """원본 → 엣지 → 외곽선 → (보정 전) → 결과 를 가로로 이어 붙인 비교 이미지."""
    found = steps.get("found", True)
    panels = [(steps["original"], "1. Original"), (steps["edges"], "2. Edges"),
              (steps["outline"], "3. Selected (manual)" if steps.get("manual")
               else "3. Detected" if found else "3. Not found")]
    if "before_dewarp" in steps:
        panels.append((steps["before_dewarp"], "4. Flattened"))
        panels.append((result, "5. Dewarped"))
    else:
        panels.append((result, "4. Scanned" if found else "4. Whole image"))

    out = []
    for img, label in panels:
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        w = int(img.shape[1] * height / img.shape[0])
        img = cv2.resize(img, (w, height))
        # 세로로 긴 결과 이미지는 폭이 좁아 제목이 잘리므로, 제목 길이만큼 좌우 여백을 줌
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
        pad = max(0, tw + 10 - w)
        img = cv2.copyMakeBorder(img, 40, 0, pad // 2, pad - pad // 2 + 10,
                                 cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.putText(img, label, (5, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        out.append(img)
    return np.hstack(out)


def collect_inputs(path):
    """
    파일이면 그 파일 하나, 폴더면 안의 이미지 파일들을 이름순으로.
    glob 은 폴더 이름의 [ ] 를 패턴으로 해석해 '스캔 [2024]' 같은 폴더를 못 읽으므로 listdir 을 쓴다.
    """
    if os.path.isdir(path):
        files = sorted(os.path.join(path, f) for f in os.listdir(path)
                       if not f.startswith(".") and f.lower().endswith(IMAGE_EXTS)
                       and os.path.isfile(os.path.join(path, f)))
        if not files:
            sys.exit(f"폴더에 이미지가 없습니다: {path}")
        return files
    return [path]


def result_names(inputs):
    """
    입력 사진마다 결과 파일 이름(확장자 제외)을 정한다.
    a.jpg 와 a.png 처럼 이름만 같은 사진이 있으면 결과가 서로 덮어쓰므로 확장자를 붙여 구분한다(a_jpg, a_png).
    윈도우는 대소문자를 구분하지 않으므로 이름 비교도 대소문자를 무시한다.
    """
    stems = [os.path.splitext(os.path.basename(p))[0] for p in inputs]
    counts = Counter(s.lower() for s in stems)
    return {p: f"{s}_{os.path.splitext(p)[1][1:]}" if counts[s.lower()] > 1 else s
            for p, s in zip(inputs, stems)}


def is_dir_like(path):
    """이미 있는 폴더이거나 / 또는 \\ 로 끝나는 경로."""
    return path.endswith(tuple(s for s in (os.sep, os.altsep) if s)) or os.path.isdir(path)


def output_paths(path, args):
    """
    결과 이미지와 비교 이미지(--demo)를 저장할 경로.
    - 사진 1장 + -o 파일 경로: 그 경로 그대로 (확장자가 없으면 .png)
    - 그 밖(폴더 입력, -o 가 폴더, -o 없음): 저장 폴더 안에 <이름>_scan.png
      gray/color 는 이름 끝에 스타일을 붙여(_scan_gray.png) bw 결과를 덮어쓰지 않게 한다.
    """
    if args.output and not args.batch and not is_dir_like(args.output):
        output = args.output
        if not os.path.splitext(output)[1]:
            output += ".png"                        # 확장자가 없으면 png 로 저장
        return output, os.path.splitext(output)[0].removesuffix("_scan") + "_demo.png"

    folder = args.output or "output"
    name = args.names[path]
    tag = "" if args.mode == "bw" else f"_{args.mode}"
    return (os.path.join(folder, f"{name}_scan{tag}.png"),
            os.path.join(folder, f"{name}{tag}_demo.png"))


def process_one(path, args):
    """
    사진 한 장 처리.
    반환: 성공하면 (결과 이미지, OCR 박스 또는 None), 실패하면 None, 수동 모드에서 취소하면 CANCELLED
    """
    try:
        image = imread(path)
    except RuntimeError as e:
        print(f"[건너뜀] {path}: {e}")
        return None
    if image is None:
        print(f"[건너뜀] 이미지를 열 수 없습니다: {path}")
        return None

    corners = None
    if args.corners:
        try:
            corners = parse_corners(args.corners)
        except ValueError as e:
            sys.exit(f"[오류] {e}")
    elif args.manual:
        try:
            corners = select_corners(image)
        except RuntimeError as e:
            sys.exit(f"[오류] {e}")
        if corners is None:
            print(f"[취소] {path}")
            return CANCELLED

    try:
        result, steps, found = scan_document(image, mode=args.mode, corners=corners,
                                             rotate=args.rotate, dewarp=args.dewarp)
    except ValueError as e:
        print(f"[건너뜀] {os.path.basename(path)}: {e}")
        return None
    if not found:
        print(f"[주의] {os.path.basename(path)}: 문서 외곽선을 찾지 못해 이미지 전체를 사용했습니다. "
              "--manual 옵션으로 모서리를 직접 지정해 보세요.")
    for note in steps["notes"]:                     # 보정을 건너뛴 경우 등
        print(f"[주의] {os.path.basename(path)}: {note}")

    output, demo_path = output_paths(path, args)
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    try:
        imwrite(output, result)
    except RuntimeError as e:
        sys.exit(f"[오류] {e}")
    print(f"저장: {output}")

    if args.demo:
        try:
            imwrite(demo_path, make_demo_image(steps, result))
        except RuntimeError as e:
            sys.exit(f"[오류] {e}")
        print(f"저장: {demo_path}")

    boxes = None
    if args.ocr or args.searchable:
        from scanner.ocr import group_lines, ocr_boxes
        try:
            boxes = ocr_boxes(steps["warped"])      # 결과 이미지와 같은 크기·좌표
        except Exception as e:
            sys.exit(f"[오류] OCR 실패: {e}\n"
                     "처음 실행할 때는 인식 모델을 내려받으므로 인터넷 연결이 필요합니다.")
        if args.ocr:
            text = "\n".join(group_lines(boxes))
            txt_path = os.path.splitext(output)[0] + ".txt"
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"저장: {txt_path}  ({len(text.splitlines())}줄 인식)")

    if args.show:
        try:
            cv2.imshow("Scanned", result)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        except cv2.error:
            print("[주의] OpenCV 창 기능을 쓸 수 없어 --show 를 건너뜁니다. "
                  "(README의 '문제 해결' 참고)")
    return result, boxes


def main():
    # 결과를 파일로 돌려받는 등 콘솔 인코딩이 한글을 못 쓰는 경우에도 멈추지 않게
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except AttributeError:
            pass

    parser = argparse.ArgumentParser(description="OpenCV 문서 스캐너")
    parser.add_argument("-i", "--image", required=True, help="입력 사진 경로 또는 사진이 든 폴더")
    parser.add_argument("-o", "--output",
                        help="결과 저장 경로. 사진 1장이면 파일 경로(이미 있는 폴더나 / 로 끝나면 그 폴더 안에 저장), "
                             "폴더를 넣으면 저장할 폴더 (기본: output/<이름>_scan.png)")
    parser.add_argument("-m", "--mode", choices=["bw", "gray", "color"], default="bw",
                        help="결과 스타일 (기본: bw)")
    parser.add_argument("-r", "--rotate", type=int, choices=[0, 90, 180, 270], default=0,
                        help="결과를 시계 방향으로 회전 (기본: 0)")
    parser.add_argument("--dewarp", choices=["edge", "text"],
                        help="휘어진 종이 보정: edge(테두리 기반, 빠름) / text(글자 줄 기반 곡면 추정)")
    parser.add_argument("--manual", action="store_true", help="창에서 네 모서리를 직접 클릭")
    parser.add_argument("--corners", help="네 모서리 좌표 직접 입력: 'x1,y1 x2,y2 x3,y3 x4,y4'")
    parser.add_argument("--ocr", action="store_true", help="텍스트 추출해서 .txt로 저장 (EasyOCR)")
    parser.add_argument("--pdf", metavar="PATH", help="결과들을 PDF 하나로 묶어 저장")
    parser.add_argument("--searchable", action="store_true",
                        help="--pdf와 함께: 글자를 검색·복사할 수 있는 PDF로 저장 (OCR 사용)")
    parser.add_argument("--demo", action="store_true", help="단계별 비교 이미지도 저장")
    parser.add_argument("--show", action="store_true", help="결과를 창으로 띄우기")
    args = parser.parse_args()

    if args.searchable and not args.pdf:
        parser.error("--searchable 은 --pdf 와 함께 사용하세요.")

    args.inputs = collect_inputs(args.image)
    args.batch = os.path.isdir(args.image)
    args.names = result_names(args.inputs)
    pages, failed = [], []
    for f in args.inputs:
        r = process_one(f, args)
        if r is None:
            failed.append(f)
        elif r is not CANCELLED:
            pages.append(r)

    if args.pdf and not pages:
        print("[주의] 저장할 결과가 없어 PDF를 만들지 않았습니다.")
    if args.pdf and pages:
        os.makedirs(os.path.dirname(args.pdf) or ".", exist_ok=True)
        if args.searchable:
            from scanner.pdf import searchable_pdf
            searchable_pdf(pages, args.pdf)
            print(f"저장: {args.pdf}  ({len(pages)}페이지, 글자 검색 가능)")
        else:
            from scanner.pdf import images_to_pdf
            images_to_pdf([img for img, _ in pages], args.pdf)
            print(f"저장: {args.pdf}  ({len(pages)}페이지)")

    # 스크립트에서 실패를 알 수 있도록 처리하지 못한 사진이 있으면 종료 코드 1
    if failed:
        if args.batch:
            print(f"[실패] {len(args.inputs)}장 중 {len(failed)}장을 처리하지 못했습니다.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
