# Face Privacy: 얼굴 자동 가림 도구

## 프로젝트 개요
웹캠 영상이나 사진에서 얼굴을 자동으로 찾아 모자이크, 블러, 검정 처리하는 도구입니다.
사진·영상을 공유할 때 초상권을 보호하는 것이 목적입니다.

## 데모
![demo](demo.png)

데모 사진: NASA 우주비행사 Eileen Collins (public domain, scikit-image 샘플). 왼쪽부터 원본, 모자이크, 블러, 검정.

## 사용 패키지
- Python 3.8.7
- opencv-python 4.10.0.84

## 설치
```bash
pip install -r requirements.txt
```

## 실행 방법
```bash
python main.py                    # 웹캠
python main.py --image photo.jpg  # 이미지 (result.png 생성)
```
| 키 | 기능 |
|---|---|
| m | 모자이크 |
| b | 블러 |
| k | 검정 가림 |
| s | 화면 저장 |
| q | 종료 |

## 파일 구성
- `main.py`: 얼굴 검출 및 실행
- `effects.py`: 가림 효과 모듈

## 한계
정면 얼굴 검출기를 사용하므로 옆얼굴이나 가려진 얼굴은 놓칠 수 있습니다.

## 참고 자료
- OpenCV Cascade Classifier: https://docs.opencv.org/4.x/db/d28/tutorial_cascade_classifier.html
웹캠 모드는 웹캠이 없어 테스트하지 못했고, 이미지 모드로 확인했습니다.