"""Experimental OCR helper - not used for the sample data in this repo.

The sample rows were entered and checked manually. This code only tries
PaddleOCR or EasyOCR, if installed, to fill some fields in the review
table. Every row must still be checked by a person before saving.
"""
import re
VEHICLE=re.compile(r"TN\s*\d{2}\s*[A-Z]{0,2}\s*\d{4}",re.I)
def preprocess(image_path):
    import cv2
    img=cv2.imread(str(image_path)); gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    gray=cv2.medianBlur(gray,3)
    return cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,10)
def ocr_lines(image_path):
    try:
        from paddleocr import PaddleOCR
        result=PaddleOCR(use_angle_cls=True,lang="en",show_log=False).ocr(str(image_path),cls=True)
        return [line[1][0] for page in result for line in page]
    except ImportError:
        import easyocr
        return easyocr.Reader(["en"],gpu=False).readtext(str(image_path),detail=0)
def parse_line(text):
    """Extract vehicle, quantity, product code and amount from one OCR line."""
    vehicle=VEHICLE.search(text)
    numbers=re.findall(r"\d+\.\d+|\d+",text)
    product=next((c for c in ("P","L","M") if re.search(rf"\b{c}\b",text)),None)
    return {"raw_text":text,"vehicle_number":vehicle.group(0).replace(" ","").upper() if vehicle else None,
            "numbers_found":numbers,"product_code":product,"needs_review":vehicle is None or product is None}
