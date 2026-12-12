# Document Scanner

비스듬히 찍은 문서 사진을 정면에서 스캔한 것처럼 펴 주는 문서 스캐너입니다.
OpenCV로 문서 영역을 찾아 원근을 보정하고, 휘어진 종이 보정, 텍스트 추출(OCR), 글자 검색이 되는 PDF 생성까지 지원합니다.
스마트폰 카메라 앱의 문서 스캔 기능을 오픈소스 라이브러리로 직접 구현하고, 처리 과정을 단계별로 확인할 수 있게 만들었습니다.

## 주요 기능

| 기능 | 설명 |
|---|---|
| 자동 스캔 | 사진에서 문서 외곽선을 찾아 정면 시점으로 펼침 |
| 수동 모드 | 자동 인식이 실패하면 네 모서리를 마우스로 직접 지정 |
| 휘어짐 보정 | 말리거나 휜 종이를 보정 (`edge`: 테두리 기반, `text`: 글자 줄 기반) |
| 스캔 스타일 | 흑백(`bw`), 회색조(`gray`), 컬러(`color`), 결과 회전 |
| OCR | EasyOCR로 한국어·영어 텍스트를 추출해 `.txt`로 저장 |
| 검색 가능한 PDF | 스캔 이미지 위에 투명한 글자 층을 넣어 검색·복사 가능한 PDF 생성 |
| 여러 장 처리 | 폴더 안의 사진을 한 번에 스캔해 PDF 한 파일로 묶기 |
| 웹 데모 | 브라우저에서 사진을 올려 결과 확인 (Gradio) |
| 입력 형식 | jpg, png, bmp, webp, tiff, heic(선택) 지원, 한글 경로·파일명 처리 |

## 데모

### 1. 자동 스캔

책상 위에 다른 물건이 함께 있어도 문서의 테두리만 찾아 정면으로 펼칩니다.

![receipt demo](results/receipt_demo.png)

| 흑백 (`bw`) | 회색조 (`gray`) |
|---|---|
| <img src="results/receipt_scan.png" width="230"> | <img src="results/receipt_gray.png" width="230"> |

### 2. 검색 가능한 PDF

`results/receipt_searchable.pdf`를 PDF 뷰어로 열어 Ctrl+F로 검색하면 이미지 속 글자 위치가 그대로 찾아집니다.
아래는 "우체국", "있습니다"를 검색한 화면입니다.

<img src="results/searchable_pdf_demo.png" width="360">

추출한 텍스트는 `results/receipt_scan.txt`에 저장됩니다. 이 예시는 영수증이 사진에서 작게 찍혀(사진의 약 5%) 오타가 많은 편이며, 문서를 가까이서 찍을수록 인식률이 올라갑니다.

### 3. 펼친 책과 휘어짐 보정

펼친 책은 모서리가 둥글고 가운데가 접혀 있어 일반적인 사각형 검출로는 찾기 어렵지만, 볼록 껍질 기반 보완 단계로 책 전체를 찾습니다.

![book demo](results/book_demo.png)

<img src="results/dewarp_compare.png" width="600">

| 방식 | 결과 |
|---|---|
| 보정 없음 | 정면으로 펴지지만 페이지가 휜 만큼 글자 줄이 굽어 있음 |
| `--dewarp edge` | 테두리를 기준으로 펴서 배경이 정리되고 테두리가 곧아짐 |
| `--dewarp text` | 두 페이지를 하나의 곡면으로 맞추려다 가운데 골에서 오히려 왜곡됨 (한 장짜리 휜 종이에 적합) |

### 4. 한계: 크게 휜 펼친 책

책을 크게 휘게 펼쳐 찍으면 두 방식 모두 페이지 안쪽 글자 줄의 휘어짐을 완전히 펴지 못합니다.

<img src="results/curved_compare.png" width="600">

### 5. 자동 인식 실패와 수동 모드

문서 위에 다른 물건이 올라가 테두리가 가려지면 자동 인식이 실패합니다. 이때는 엉뚱한 영역을 잡지 않고 `NOT FOUND`로 표시한 뒤 수동 모드를 안내합니다.

![auto fail](results/overlap_auto_demo.png)

수동 모드(`--manual`)에서는 네 모서리를 직접 지정해 원하는 영역만 펼칠 수 있습니다. 아래는 펼친 책에서 한쪽 페이지만 골라 스캔한 예시입니다.

![manual](results/book_page_manual_demo.png)

### 6. 웹 데모

![web demo](results/web_demo.png)

## 설치

Python 3.10 이상이 필요합니다.

```bash
pip install -r requirements.txt
```

| 패키지 | 테스트한 버전 | 용도 |
|---|---|---|
| Python | 3.13.18 | |
| opencv-python | 5.0.0 | 엣지·윤곽선 검출, 원근 변환, remap, 이진화 |
| numpy | 2.5.3 | 좌표 계산, 다항식 피팅 |
| page-dewarp | 0.3.4 | 글자 줄 기반 곡면 보정 (`--dewarp text`) |
| easyocr | 1.7.2 | 텍스트 인식 (PyTorch 2.15.0) |
| pymupdf | 2.2 | 검색 가능한 PDF 생성 |
| img2pdf | 0.6.3 | 일반 PDF 생성 |
| gradio | 6.33.0 | 웹 데모 |
| pillow-heif (선택) | 1.9.0 | 아이폰 사진(.heic) 읽기 |

- EasyOCR은 PyTorch를 함께 설치하므로 용량이 큽니다. OCR을 처음 실행할 때 인식 모델을 내려받아 시간이 걸립니다.
- 아이폰 사진(.heic)을 쓰려면 `pip install pillow-heif`를 추가로 설치하거나, 사진을 jpg로 변환해서 사용하세요.

## 실행 방법

### 명령줄 (CLI)

```bash
# 자동 스캔 (결과: output/<이름>_scan.png)
python scan.py -i samples/receipt.jpg

# 회전 + 단계별 비교 이미지 저장
python scan.py -i samples/receipt.jpg -r 90 --demo

# 흑백 대신 회색조 (결과: output/<이름>_scan_gray.png, 흑백 결과를 덮어쓰지 않음)
python scan.py -i samples/receipt.jpg -r 90 -m gray

# 휘어짐 보정
python scan.py -i samples/book.jpg -r 270 --dewarp edge
python scan.py -i samples/book.jpg -r 270 --dewarp text

# 텍스트 추출 (결과: output/<이름>_scan.txt)
python scan.py -i samples/receipt.jpg -r 90 --ocr

# 검색 가능한 PDF
python scan.py -i samples/receipt.jpg -r 90 -m gray --pdf output/receipt_searchable.pdf --searchable

# 수동 모드: 창에서 네 모서리를 클릭하고 Enter
python scan.py -i samples/book.jpg -r 270 --manual

# 수동 모드: 좌표 직접 입력 (책의 한쪽 페이지만 선택)
python scan.py -i samples/book.jpg -r 270 -m color --corners "360,905 990,850 1020,1345 410,1365"

# 폴더 안의 사진을 모두 스캔해 PDF로 묶기 (각 결과 이미지는 -o 로 지정한 폴더에 저장)
python scan.py -i samples -o output/all --pdf output/all_scans.pdf
```

| 옵션 | 설명 |
|---|---|
| `-i`, `--image` | 입력 사진 또는 사진이 든 폴더 (필수) |
| `-o`, `--output` | 저장 경로. 사진 1장이면 파일 경로(이미 있는 폴더이거나 `/`로 끝나면 그 폴더 안에 저장), 폴더 입력이면 저장 폴더 (기본: `output/`) |
| `-m`, `--mode` | `bw`(기본), `gray`, `color` |
| `-r`, `--rotate` | 결과를 시계 방향으로 회전: `0`(기본), `90`, `180`, `270` |
| `--dewarp` | 휘어짐 보정: `edge` 또는 `text` |
| `--manual` | 창에서 네 모서리 직접 지정 (`R`: 다시 지정, `Esc`: 취소) |
| `--corners` | 네 모서리 좌표 입력 `"x1,y1 x2,y2 x3,y3 x4,y4"` |
| `--ocr` | 텍스트를 추출해 `.txt`로 저장 |
| `--pdf` | 결과를 PDF 한 파일로 저장 |
| `--searchable` | `--pdf`와 함께 사용, 글자 검색이 되는 PDF로 저장 |
| `--demo` | 단계별 비교 이미지 저장 |
| `--show` | 결과를 창으로 표시 |

`--dewarp text`는 글자 줄이 가로 방향이어야 하므로, 글자가 누워 있으면 `-r`로 회전을 함께 지정하세요. 회전 후 보정 순서로 처리됩니다.

결과 파일 이름은 `<이름>_scan.png`이고, `-m gray`/`-m color`는 `<이름>_scan_gray.png`처럼 스타일이 붙어 흑백 결과를 덮어쓰지 않습니다. 폴더 안에 `a.jpg`와 `a.png`처럼 이름이 같은 사진이 있으면 `a_jpg_scan.png`, `a_png_scan.png`로 나눠 저장합니다. 처리하지 못한 사진이 하나라도 있으면 종료 코드 1로 끝나므로 스크립트에서 실패를 확인할 수 있습니다.

### 웹 데모

```bash
python app.py
```

브라우저에서 http://127.0.0.1:7860 에 접속해 사진을 올리고 스캔 버튼을 누릅니다. "텍스트 추출 + 검색 가능한 PDF"를 선택하면 인식된 텍스트와 PDF 다운로드가 함께 제공됩니다.

## 동작 원리

1. **엣지 검출**: 흑백 변환, 가우시안 블러, Canny 엣지 검출 후 팽창(dilate)으로 끊긴 선을 연결합니다.
2. **문서 외곽선 찾기**: 면적이 큰 윤곽선부터 다각형 근사(`approxPolyDP`)를 해서 꼭짓점이 4개인 것을 문서로 판단합니다.
   - 작게 찍힌 문서(사진의 3~10%)는 안쪽이 종이처럼 밝고 색이 옅을 때만 인정해, 휴대폰 같은 네모난 물건과 구분합니다.
   - 모서리가 둥글거나 테두리가 끊긴 경우(펼친 책 등)는 윤곽선의 볼록 껍질(`convexHull`)로 사각형을 다시 만들고, 윤곽선 점의 절반 이상이 사각형 테두리를 따라 있을 때만 인정합니다.
3. **원근 변환**: 네 꼭짓점을 중심점 기준 각도로 정렬해 [좌상, 우상, 우하, 좌하] 순서를 정하고, `getPerspectiveTransform`과 `warpPerspective`로 펼칩니다. 흔히 쓰는 `x+y`, `y-x` 기준 정렬은 종이가 45° 가까이 기울면 같은 점을 두 번 골라 실패하기 때문에 각도 정렬을 사용했습니다.
4. **휘어짐 보정 (선택)**
   - `edge` (직접 구현): 종이 영역을 이진화로 찾고, 행마다 좌우 테두리 위치를 3차 다항식으로 근사한 뒤 테두리가 일직선이 되도록 `cv2.remap`으로 펼칩니다. 세로 방향도 같은 방식으로 보정합니다. 그림자가 진해 테두리가 종이 안쪽에 잡히면(펼칠 폭이 원래의 80% 미만이거나 좌우가 뒤바뀐 행이 있으면) 글자가 잘리지 않도록 보정을 건너뛰고 안내합니다.
   - `text` (page-dewarp): 글자 줄을 찾아 종이를 3차 곡면으로 모델링하고, 글자 줄이 곧게 펴지도록 곡면을 최적화합니다.
5. **스캔 효과**: 적응형 이진화(`adaptiveThreshold`)로 그림자를 줄여 흑백 스캔본처럼 만듭니다.
6. **OCR (선택)**: 회색조 변환과 CLAHE로 대비를 높이고 크기를 맞춘 뒤 EasyOCR로 인식하고, 글자 상자를 줄 단위로 정렬합니다.
7. **검색 가능한 PDF (선택)**: PyMuPDF로 스캔 이미지를 페이지에 넣고, OCR 글자 상자 위치에 보이지 않는 글자(`render_mode=3`)를 상자 폭에 맞춰 배치합니다. 한글 폰트는 실제로 쓴 글자만 남겨(서브셋) 넣으므로 파일이 작습니다.

## 폴더 구조

```
junho-lee/
├── scan.py            # CLI 실행 스크립트
├── app.py             # 웹 데모 (Gradio)
├── scanner/
│   ├── __init__.py    # 전체 처리 과정 (scan_document)
│   ├── detect.py      # 엣지, 문서 외곽선 검출
│   ├── transform.py   # 꼭짓점 정렬, 원근 변환
│   ├── dewarp.py      # 휘어짐 보정 (edge, text)
│   ├── enhance.py     # 스캔 효과 (이진화, 대비 향상)
│   ├── io.py          # 이미지 읽기·저장 (한글 경로, heic)
│   ├── manual.py      # 수동 모서리 지정
│   ├── ocr.py         # 텍스트 추출
│   └── pdf.py         # PDF 생성, 검색 가능한 PDF
├── samples/           # 입력 예시 사진
├── results/           # README에 쓰인 결과 이미지
├── output/            # 직접 실행한 결과가 저장되는 곳 (git에 올라가지 않음)
└── requirements.txt
```

## 한계와 개선 방향

- 문서가 다른 물건에 가려지거나 배경과 색이 비슷하면 자동 인식이 실패합니다. 이 경우 수동 모드를 사용합니다.
- 펼친 책을 크게 휘게 찍으면 두 보정 방식 모두 페이지 안쪽의 휘어짐을 완전히 펴지 못하며, `text` 방식은 양쪽 펼침에서 가운데 골 때문에 오히려 왜곡됩니다.
- `text` 방식은 글자 줄이 적은 문서(그림, 사진 위주)에서는 곡면을 추정하지 못합니다.
- 문서가 사진 넓이의 3% 미만으로 작게 찍히면 찾지 못하며, 작게 찍힌 문서나 작은 글씨는 OCR 오타가 늘어납니다. 오타가 난 단어는 PDF에서 검색되지 않습니다.
- 개선 방향: 펼친 책의 가운데 골을 찾아 페이지를 나눈 뒤 각각 보정, 딥러닝 기반 문서 영역 검출, 글자 방향을 판별해 회전 자동화, OCR 결과 맞춤법 보정

## 문제 해결

- **`--manual` 실행 시 `The function is not implemented` 에러**: EasyOCR 설치 시 창 기능이 없는 `opencv-python-headless`가 함께 설치되어 생기는 문제입니다.
  ```bash
  pip uninstall -y opencv-python-headless opencv-python
  pip install opencv-python
  ```
- **`이미지를 열 수 없습니다`**: 파일 이름과 경로를 확인하세요. 윈도우에서 확장자가 숨겨져 있으면 실제 이름이 `사진.jpg.jpg`일 수 있습니다. 0바이트이거나 손상된 파일도 이 메시지가 나옵니다.
- **`선택한 네 점이 사각형을 이루지 않습니다`**: 수동 모드에서 점을 너무 가깝게 또는 한 줄로 찍은 경우입니다. 네 모서리를 다시 지정하세요.
- **문서를 찾지 못할 때**: 네 모서리가 모두 보이게, 다른 물건과 겹치지 않게 찍으면 인식이 잘 됩니다.
- **`edge 보정을 건너뛰었습니다`**: 종이에 그림자가 진하게 졌거나 배경이 종이와 비슷한 밝기라 테두리를 믿을 수 없는 경우입니다. 글자가 잘리지 않도록 보정 없이 펼친 결과를 저장합니다. 그림자 없이 어두운 배경 위에서 다시 찍어 보세요.

## 참고 자료

- PyImageSearch, How to Build a Kick-Ass Mobile Document Scanner in Just 5 Minutes: https://pyimagesearch.com/2014/09/01/build-kick-ass-mobile-document-scanner-just-5-minutes/
- PyImageSearch, 4 Point OpenCV getPerspective Transform Example: https://pyimagesearch.com/2014/08/25/4-point-opencv-getperspective-transform-example/
- Matt Zucker, Page dewarping: https://mzucker.github.io/2016/08/15/page-dewarping.html
- page-dewarp: https://github.com/lmmx/page-dewarp
- OpenCV, Canny Edge Detection: https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html
- OpenCV, Contours: Getting Started: https://docs.opencv.org/4.x/d4/d73/tutorial_py_contours_begin.html
- OpenCV, Geometric Transformations of Images: https://docs.opencv.org/4.x/da/d6e/tutorial_py_geometric_transformations.html
- OpenCV, Image Thresholding: https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html
- OpenCV, Mouse as a Paint-Brush: https://docs.opencv.org/4.x/db/d5b/tutorial_py_mouse_handling.html
- EasyOCR: https://github.com/JaidedAI/EasyOCR
- PyMuPDF: https://pymupdf.readthedocs.io/
- img2pdf: https://gitlab.mister-muffin.de/josch/img2pdf
- pillow-heif: https://github.com/bigcat88/pillow_heif
- Gradio: https://www.gradio.app/docs
