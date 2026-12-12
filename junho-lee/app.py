"""
Gradio 웹 데모

    python app.py
    → 브라우저에서 http://127.0.0.1:7860 접속
"""
import os
import tempfile

import cv2
import gradio as gr

from scanner import scan_document

ROTATIONS = {"0°": 0, "90°": 90, "180°": 180, "270°": 270}
MODES = {"흑백 (bw)": "bw", "회색조 (gray)": "gray", "컬러 (color)": "color"}
DEWARPS = {"안 함": None, "테두리 기반 (edge)": "edge", "글자 줄 기반 (text)": "text"}


def run(image_rgb, mode_label, rotate_label, dewarp_label, use_ocr):
    if image_rgb is None:
        return None, None, "사진을 올려 주세요.", None

    if image_rgb.ndim == 2:                     # 흑백 이미지
        image = image_rgb
    elif image_rgb.shape[2] == 4:               # 투명 배경(RGBA) 이미지
        image = cv2.cvtColor(image_rgb, cv2.COLOR_RGBA2BGR)
    else:
        image = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
    result, steps, found = scan_document(image, mode=MODES[mode_label],
                                         rotate=ROTATIONS[rotate_label],
                                         dewarp=DEWARPS[dewarp_label])

    outline = cv2.cvtColor(steps["outline"], cv2.COLOR_BGR2RGB)
    result_rgb = result if result.ndim == 2 else cv2.cvtColor(result, cv2.COLOR_BGR2RGB)

    msg = "문서를 찾았습니다." if found else \
        "문서 외곽선을 찾지 못해 이미지 전체를 사용했습니다. 네 모서리가 모두 보이고 다른 물건과 겹치지 않게 다시 찍어 보세요."
    for note in steps["notes"]:                 # 보정을 건너뛴 경우 등 안내
        msg += "\n" + note

    pdf_path = None
    if use_ocr:
        from scanner.ocr import group_lines, ocr_boxes
        from scanner.pdf import searchable_pdf
        try:
            boxes = ocr_boxes(steps["warped"])
        except Exception as e:
            msg += f"\n\nOCR 실패: {e}\n(처음 실행할 때는 인식 모델을 내려받으므로 인터넷 연결이 필요합니다.)"
            return outline, result_rgb, msg, None
        text = "\n".join(group_lines(boxes))
        msg += "\n\n--- 인식된 텍스트 ---\n" + (text or "(인식된 텍스트 없음)")
        pdf_path = os.path.join(tempfile.mkdtemp(), "scan_searchable.pdf")
        searchable_pdf([(result, boxes)], pdf_path)
    return outline, result_rgb, msg, pdf_path


with gr.Blocks(title="Document Scanner") as demo:
    gr.Markdown("# Document Scanner\n비스듬히 찍은 문서 사진을 올리면 정면 스캔본으로 펴 줍니다.")
    with gr.Row():
        with gr.Column():
            inp = gr.Image(label="입력 사진", type="numpy", height=360)
            mode = gr.Radio(list(MODES), value="흑백 (bw)", label="스타일")
            rotate = gr.Radio(list(ROTATIONS), value="0°", label="결과 회전 (시계 방향)")
            dewarp = gr.Radio(list(DEWARPS), value="안 함", label="휘어진 종이 보정")
            ocr = gr.Checkbox(label="텍스트 추출 + 검색 가능한 PDF (OCR, 처음엔 모델 다운로드로 느림)")
            btn = gr.Button("스캔", variant="primary")
        with gr.Column():
            out_outline = gr.Image(label="검출된 문서 영역", height=300)
            out_result = gr.Image(label="스캔 결과", height=420)
            out_text = gr.Textbox(label="결과 / 텍스트", lines=6)
            out_pdf = gr.File(label="검색 가능한 PDF 다운로드")

    btn.click(run, [inp, mode, rotate, dewarp, ocr], [out_outline, out_result, out_text, out_pdf])

if __name__ == "__main__":
    demo.launch()
