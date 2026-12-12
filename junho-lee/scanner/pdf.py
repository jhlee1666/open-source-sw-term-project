"""스캔 결과를 PDF로 저장 (일반 PDF / 검색 가능한 PDF)."""
import cv2
import img2pdf


def _encode_jpg(img, quality=90):
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("이미지 인코딩 실패")
    return buf.tobytes()


def images_to_pdf(images, output_path, quality=90):
    """OpenCV 이미지(numpy 배열) 목록을 순서대로 PDF 한 파일로 저장한다."""
    with open(output_path, "wb") as f:
        f.write(img2pdf.convert([_encode_jpg(img, quality) for img in images]))
    return output_path


def searchable_pdf(pages, output_path, dpi=200, quality=90):
    """
    검색 가능한 PDF 만들기.

    각 페이지에 스캔 이미지를 깔고, 그 위에 OCR로 읽은 글자를
    '보이지 않는 글자(render_mode=3)'로 같은 위치에 넣는다.
    보기에는 스캔본 그대로지만 글자를 드래그해 복사하거나 Ctrl+F로 검색할 수 있다.

    pages: [(이미지, ocr_boxes 결과), ...]  (박스 좌표는 이미지 픽셀 기준)
    """
    import pymupdf

    font = pymupdf.Font("korea")              # PyMuPDF 내장 한글 지원 폰트
    doc = pymupdf.open()
    scale = 72.0 / dpi                        # 픽셀 → PDF 포인트

    for image, boxes in pages:
        h, w = image.shape[:2]
        page = doc.new_page(width=w * scale, height=h * scale)
        page.insert_image(page.rect, stream=_encode_jpg(image, quality))
        page.insert_font(fontname="kr", fontbuffer=font.buffer)

        for box, text, _ in boxes:
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            x0, x1 = min(xs) * scale, max(xs) * scale
            y0, y1 = min(ys) * scale, max(ys) * scale
            fontsize = max(1.0, (y1 - y0) * 0.8)
            natural = font.text_length(text, fontsize=fontsize)
            if natural <= 0:
                continue
            # 글자 폭을 상자 폭에 맞게 가로로 늘이거나 줄여서, 선택 영역이 글자와 겹치게 함
            origin = pymupdf.Point(x0, y1 - (y1 - y0) * 0.15)
            stretch = pymupdf.Matrix((x1 - x0) / natural, 1)
            page.insert_text(origin, text, fontname="kr", fontsize=fontsize,
                             render_mode=3, morph=(origin, stretch))

    # 한글 폰트를 통째로 넣으면 1~2MB가 늘어나므로, 실제로 쓴 글자만 남긴다 (1페이지 기준 약 1/8 크기).
    # 서브셋 만들기에 실패해도 PDF는 저장되도록 전체 폰트로 둔다.
    try:
        doc.subset_fonts()
    except Exception:
        pass
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()
    return output_path
