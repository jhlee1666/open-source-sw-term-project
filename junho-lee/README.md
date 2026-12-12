# 📄 Document Scanner (OpenCV + EasyOCR)

비스듬히 찍은 종이 사진을 **정면에서 스캔한 것처럼** 펴 주고, 휘어진 종이를 보정하고, **글자를 검색할 수 있는 PDF**까지 만들어 주는 문서 스캐너입니다.
스마트폰 카메라 앱의 "문서 스캔" 기능을 OpenCV와 오픈소스 라이브러리로 직접 구현하고, 처리 과정을 단계별로 확인할 수 있게 만들었습니다.
명령줄(CLI)과 웹 화면(Gradio) 두 가지 방식으로 사용할 수 있습니다.

## 프로젝트 개요

| 기능 | 설명 |
|---|---|
| 자동 스캔 | 사진에서 문서 외곽선을 찾아 정면 시점으로 펼침 |
| 수동 모드 | 자동 인식이 실패하면 마우스로 네 모서리를 직접 지정 |
| 휘어진 종이 보정 | 말리거나 휜 종이를 평평하게 보정 (테두리 기반 / 글자 줄 기반 두 가지 방식) |
| 스캔 스타일 | 흑백(bw) / 회색조(gray) / 컬러(color), 결과 회전 |
| OCR | EasyOCR로 한국어·영어 텍스트를 추출해 `.txt`로 저장 |
| 검색 가능한 PDF | 스캔 이미지 위에 투명한 글자 층을 깔아, 보기엔 스캔본 그대로지만 글자 검색·복사 가능 |
| PDF 묶기 | 폴더 안 사진 여러 장을 스캔해 PDF 한 파일로 저장 |
| 웹 데모 | 브라우저에서 사진을 올려 바로 결과 확인, 검색 가능한 PDF 다운로드 |
| 다양한 형식 | jpg, png, bmp, webp, tiff 지원, 아이폰 사진(heic)은 `pillow-heif` 설치 시 지원. 한글 경로·파일명도 처리 |

### 처리 과정

1. **엣지 검출**: 흑백 변환 → 가우시안 블러 → Canny 엣지 검출 → 팽창(dilate)으로 끊긴 선 연결
2. **문서 외곽선 찾기**: 윤곽선 중 면적이 큰 순서로 다각형 근사(`approxPolyDP`)를 해서 꼭짓점이 4개인 것을 문서로 판단
   - 보완: 펼친 책처럼 모서리가 둥글거나 테두리가 끊긴 선이면 위 방법으로 못 찾으므로, 윤곽선의 볼록 껍질(`convexHull`)로 다시 사각형을 만든다. 이때 물건이 뒤엉킨 사진에서 엉뚱한 덩어리를 문서로 착각하지 않도록, 윤곽선 점의 절반 이상이 사각형 테두리를 따라 있을 때만 인정한다
   - 네 꼭짓점은 중심점 기준 각도로 정렬한다. 흔히 쓰는 `x+y`, `y-x` 최솟값/최댓값 방식은 종이가 45° 가까이 기울면 같은 점을 두 번 골라 사각형이 선으로 찌그러지는 문제가 있다
3. **원근 변환**: 네 꼭짓점을 [좌상, 우상, 우하, 좌하]로 정렬한 뒤 `getPerspectiveTransform` → `warpPerspective`로 펼침
4. **휘어짐 보정 (선택)**
   - **edge (테두리 기반, 직접 구현)**: 종이 영역을 이진화로 찾고, 행마다 좌우 테두리 위치를 구해 3차 다항식으로 매끄럽게 만든 뒤, 테두리가 일직선이 되도록 `cv2.remap`으로 늘임. 세로 방향(위·아래 테두리)도 같은 방식으로 한 번 더 보정
   - **text (글자 줄 기반)**: `page-dewarp` 라이브러리로 글자 줄을 찾아 종이를 3차 곡면으로 모델링하고, 글자 줄이 곧게 펴지도록 곡면 파라미터를 최적화해 다시 그림. 남은 배경은 edge 방식으로 잘라냄
   - 휘어서 삐져나온 부분이 잘리지 않도록, 보정할 때는 문서 영역을 5% 넓혀서 먼저 펼침
5. **스캔 효과**: 적응형 이진화(`adaptiveThreshold`)로 그림자를 줄이고 흑백 스캔본처럼 다듬기
6. **OCR (선택)**: 펼친 이미지를 회색조 + CLAHE로 대비를 높이고 크기를 맞춘 뒤 EasyOCR로 인식, 글자 상자를 줄 단위로 정렬
7. **검색 가능한 PDF (선택)**: PyMuPDF로 페이지에 스캔 이미지를 넣고, OCR 글자 상자 위치에 **보이지 않는 글자**(`render_mode=3`)를 상자 폭에 맞게 늘여서 배치

## 데모

### 1. 자동 스캔: 물건 사이에서 종이만 찾기

책상 위에 스피커, 마우스, 보조배터리 등이 함께 있어도 영수증 테두리만 정확히 찾아 정면으로 펼칩니다.

![receipt demo](results/receipt_demo.png)

| 결과 (bw) | 결과 (gray) |
|---|---|
| <img src="results/receipt_scan.png" width="230"> | <img src="results/receipt_gray.png" width="230"> |

### 2. 검색 가능한 PDF + OCR

`results/receipt_searchable.pdf`를 PDF 뷰어로 열어 Ctrl+F로 검색하면, 스캔 이미지 속 글자 위치가 그대로 찾아집니다. (아래는 "우체국", "있습니다"를 검색한 화면)

<img src="results/searchable_pdf_demo.png" width="360">

OCR로 추출한 텍스트는 `results/receipt_scan.txt`에 저장됩니다. 이 사진은 영수증이 화면에서 작게 찍혀(사진의 약 5%) 글자 해상도가 낮기 때문에 오타가 많습니다. 문서를 가까이서 찍을수록 인식률이 올라갑니다.

### 3. 펼친 책 + 휘어짐 보정

펼친 책은 모서리가 둥글고 가운데가 접혀 있어 일반적인 사각형 검출로는 찾지 못하지만, 볼록 껍질 기반 보완 단계로 책 전체를 찾습니다.

![book demo](results/book_demo.png)

보정 방식 비교:

<img src="results/dewarp_compare.png" width="600">

- **보정 없음**: 정면으로 펴지지만 페이지가 휜 만큼 글자 줄이 살짝 굽어 있습니다.
- **`--dewarp edge`**: 종이 테두리를 기준으로 펴서 주변 배경이 정리되고 테두리가 곧아집니다.
- **`--dewarp text`**: 두 페이지를 하나의 곡면으로 맞추려다 가운데 접힌 골에서 오히려 왜곡되고 흐려집니다. (한 장짜리 휜 종이에 적합한 방식)

### 4. 한계: 크게 휜 펼친 책

책을 크게 휘게 펼쳐 찍으면, 두 방식 모두 페이지 안쪽 글자 줄의 휘어짐을 완전히 펴지 못합니다. 이를 해결하려면 가운데 골을 찾아 **페이지를 한 장씩 나눈 뒤 각각 보정**하는 단계가 필요합니다. (개선 방향 참고)

<img src="results/curved_compare.png" width="600">

### 5. 자동 인식 실패 → 수동 모드로 해결

종이가 키보드·상자와 겹쳐 있고 많이 구겨진 사진은 외곽선이 닫힌 사각형으로 잡히지 않아 자동 인식이 실패합니다. 이때는 엉뚱한 영역을 잡지 않고 수동 모드를 안내합니다.

![messy auto](results/messy_auto_demo.png)

`--manual` 옵션으로 네 모서리를 직접 클릭하면 제대로 펼쳐집니다.

![messy manual](results/messy_manual_demo.png)

### 6. 웹 데모 (Gradio)

![web demo](results/web_demo.png)

## 사용한 패키지

| 패키지 | 테스트한 버전 | 용도 |
|---|---|---|
| Python | 3.13 (3.10 이상) | |
| opencv-python | 5.0.0 (4.8 이상) | 엣지·윤곽선 검출, 원근 변환, remap, 이진화 |
| numpy | 2.5.3 | 좌표 계산, 다항식 피팅 |
| page-dewarp | 0.3.4 | 글자 줄 기반 곡면 보정 (`--dewarp text`) |
| easyocr | 1.7.2 | 텍스트 인식 (PyTorch 기반) |
| pymupdf | 2.2 | 검색 가능한 PDF 생성 |
| img2pdf | 0.6.3 | 일반 PDF 생성 |
| gradio | 6.33.0 | 웹 데모 |
| pillow-heif (선택) | 1.9.0 | 아이폰 사진(.heic) 읽기 |

```bash
pip install -r requirements.txt
```

> EasyOCR은 PyTorch를 함께 설치하므로 용량이 큽니다(수백 MB~). OCR을 처음 실행할 때 인식 모델을 자동으로 내려받아서 시간이 조금 걸립니다.
>
> 아이폰 사진(.heic)을 쓰려면 `pip install pillow-heif` 를 추가로 설치하세요. 없으면 jpg로 변환해서 사용하면 됩니다.

## 실행 방법

### 명령줄 (CLI)

```bash
# 기본 자동 스캔 → results/<이름>_scan.png
python scan.py -i samples/receipt.jpg

# 결과 회전(시계 방향 90/180/270) + 단계별 비교 이미지 저장
python scan.py -i samples/receipt.jpg -r 90 --demo

# 휘어진 종이 보정
python scan.py -i samples/book.jpg -r 270 --dewarp edge       # 테두리 기반 (빠름)
python scan.py -i samples/book.jpg -r 270 --dewarp text       # 글자 줄 기반 곡면 추정

# 스타일 변경
python scan.py -i samples/receipt.jpg -m gray

# 텍스트 추출 → results/<이름>_scan.txt
python scan.py -i samples/receipt.jpg -r 90 --ocr

# 검색 가능한 PDF
python scan.py -i samples/receipt.jpg -r 90 -m gray --dewarp edge --pdf results/receipt_searchable.pdf --searchable

# 수동 모드: 창에서 네 모서리 클릭 (순서 상관없음) → Enter
python scan.py -i samples/messy.jpg --manual -r 180

# 수동 모드(좌표 직접 입력)
python scan.py -i samples/messy.jpg --corners "135,131 1089,176 1107,1573 198,1518" -r 180

# 폴더 안 사진 전부 스캔해서 PDF 하나로 (각 결과 이미지는 -o 폴더에 저장)
python scan.py -i samples -o out --pdf out/all_scans.pdf
```

| 옵션 | 설명 |
|---|---|
| `-i`, `--image` | 입력 사진 경로 또는 사진이 든 폴더 (필수) |
| `-o`, `--output` | 결과 저장 경로. 사진 1장이면 파일 경로, 폴더를 넣으면 저장할 폴더 |
| `-m`, `--mode` | `bw`(기본), `gray`, `color` |
| `-r`, `--rotate` | 결과 회전: `0`(기본), `90`, `180`, `270` |
| `--dewarp` | 휘어진 종이 보정: `edge`(테두리 기반) / `text`(글자 줄 기반) |
| `--manual` | 창에서 네 모서리 직접 클릭 (`R`: 다시 찍기, `Esc`: 취소) |
| `--corners` | 네 모서리 좌표 직접 입력 `"x1,y1 x2,y2 x3,y3 x4,y4"` |
| `--ocr` | 텍스트 추출해서 `.txt` 저장 |
| `--pdf` | 결과를 PDF 한 파일로 저장 |
| `--searchable` | `--pdf`와 함께: 글자 검색·복사가 되는 PDF로 저장 |
| `--demo` | 단계별 비교 이미지 저장 |
| `--show` | 결과를 창으로 띄우기 |

> `--dewarp text`는 글자 줄이 가로여야 하므로, 글자가 누워 있으면 `-r`로 회전도 함께 지정하세요. (회전 → 보정 순서로 처리됩니다)

### 웹 데모

```bash
python app.py
```
브라우저에서 http://127.0.0.1:7860 으로 접속해 사진을 올리고 **스캔** 버튼을 누릅니다.
"텍스트 추출 + 검색 가능한 PDF"를 체크하면 인식된 텍스트와 PDF 다운로드가 함께 나옵니다.

### 문제 해결

- **`--manual` 실행 시 `The function is not implemented` 에러**: EasyOCR을 설치하면서 창 기능이 없는 `opencv-python-headless`가 함께 설치되어 생기는 문제입니다. 아래처럼 다시 설치하세요.
  ```bash
  pip uninstall -y opencv-python-headless opencv-python
  pip install opencv-python
  ```
- **`선택한 네 점이 사각형을 이루지 않습니다`**: 수동 모드에서 점을 너무 가깝게 찍었거나 한 줄 위에 찍은 경우입니다. 종이의 네 모서리를 다시 지정하세요.
- **`이미지를 열 수 없습니다`**: 파일 이름과 경로를 확인하세요. 0바이트이거나 손상된 파일도 이 메시지가 나옵니다. 윈도우에서 확장자가 숨겨져 있으면 실제 이름이 `사진.jpg.jpg`일 수 있습니다. (`dir` 명령으로 확인)

### 잘 찍는 팁

- 종이와 **색이 대비되는 어두운 배경** 위에 놓고 찍기
- 종이가 **다른 물건과 닿거나 겹치지 않게**, 네 모서리가 모두 보이게
- 종이가 화면의 절반 이상을 차지하도록

## 폴더 구조

```
doc-scanner/
├── scan.py            # CLI 실행 스크립트
├── app.py             # Gradio 웹 데모
├── scanner/           # 직접 만든 패키지
│   ├── __init__.py    # scan_document(), detect_corners(): 전체 파이프라인
│   ├── detect.py      # 엣지 / 문서 외곽선 검출
│   ├── transform.py   # 꼭짓점 정렬, 원근 변환
│   ├── dewarp.py      # 휘어진 종이 보정 (edge / text)
│   ├── enhance.py     # 스캔 효과 (이진화, 대비 향상)
│   ├── io.py          # 이미지 읽기/저장 (한글 경로, heic 지원)
│   ├── manual.py      # 수동 모서리 선택 (마우스 클릭 / 좌표 입력)
│   ├── ocr.py         # EasyOCR 텍스트 추출, 글자 상자 좌표
│   └── pdf.py         # PDF 묶기, 검색 가능한 PDF
├── samples/           # 입력 예시 사진
├── results/           # 실행 결과
└── requirements.txt
```

## 한계와 개선 방향

- 종이가 배경과 색이 비슷하거나 다른 물건과 겹치면 자동 인식이 실패합니다. (→ 수동 모드로 대응)
- `--dewarp edge`는 테두리를 기준으로 펴기 때문에, 종이 가운데만 크게 휜 경우(책 가운데 접힌 부분 등)는 보정이 부족할 수 있습니다. 이럴 때는 `--dewarp text`가 더 낫습니다.
- 펼친 책을 크게 휘게 찍으면 두 보정 방식 모두 페이지 안쪽의 휘어짐을 완전히 펴지 못합니다. `--dewarp text`는 양쪽 펼침에서 가운데 골 때문에 오히려 왜곡됩니다.
- 문서가 사진에서 아주 작게(사진 넓이의 3% 미만) 찍히면 찾지 못하고, 작게 찍힌 문서는 OCR 정확도도 떨어집니다.
- `--dewarp text`는 글자 줄이 적은 문서(사진 위주, 그림 위주)에서는 곡면을 추정하지 못해 효과가 없습니다.
- 작은 글씨나 구겨진 종이는 OCR 오타가 생기고, 오타가 난 단어는 PDF에서 검색되지 않습니다. 사진을 가까이서 고해상도로 찍으면 인식률이 올라갑니다.
- 윈도우에서 `cv2.imread`는 한글 경로를 읽지 못하는 문제가 있어, `np.fromfile` + `cv2.imdecode`로 직접 읽도록 처리했습니다.
- 개선 아이디어: 펼친 책의 가운데 골을 찾아 페이지를 나눈 뒤 각각 곡면 보정, 딥러닝 기반 문서 영역 검출, 글자 방향 자동 판별로 회전 자동화, OCR 결과 맞춤법 보정

## 참고 자료

- PyImageSearch, *How to Build a Kick-Ass Mobile Document Scanner in Just 5 Minutes*: https://pyimagesearch.com/2014/09/01/build-kick-ass-mobile-document-scanner-just-5-minutes/
- PyImageSearch, *4 Point OpenCV getPerspective Transform Example*: https://pyimagesearch.com/2014/08/25/4-point-opencv-getperspective-transform-example/
- Matt Zucker, *Page dewarping* (글자 줄 기반 곡면 보정 원리): https://mzucker.github.io/2016/08/15/page-dewarping.html
- page-dewarp 라이브러리: https://github.com/lmmx/page-dewarp
- OpenCV 공식 문서, Canny Edge Detection: https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html
- OpenCV 공식 문서, Contours: https://docs.opencv.org/4.x/d4/d73/tutorial_py_contours_begin.html
- OpenCV 공식 문서, Geometric Transformations: https://docs.opencv.org/4.x/da/d6e/tutorial_py_geometric_transformations.html
- OpenCV 공식 문서, Image Thresholding: https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html
- OpenCV 공식 문서, Mouse as a Paint-Brush: https://docs.opencv.org/4.x/db/d5b/tutorial_py_mouse_handling.html
- EasyOCR: https://github.com/JaidedAI/EasyOCR
- PyMuPDF 문서 (텍스트 삽입, render_mode): https://pymupdf.readthedocs.io/
- img2pdf: https://gitlab.mister-muffin.de/josch/img2pdf
- pillow-heif: https://github.com/bigcat88/pillow_heif
- Gradio 공식 문서: https://www.gradio.app/docs
