# src/pipelines/pipeline_a/ocr_extractor.py
import warnings
from urllib3.exceptions import NotOpenSSLWarning
warnings.filterwarnings('ignore', category=NotOpenSSLWarning)

from paddleocr import PaddleOCR
import os
import re
import logging

logging.getLogger('ppocr').setLevel(logging.ERROR)

UPLOADED_DIR = "data/uploadednametemplate"

def get_active_nameplate_image():
    if not os.path.exists(UPLOADED_DIR):
        os.makedirs(UPLOADED_DIR, exist_ok=True)
    
    valid_extensions = ('.jpg', '.jpeg', '.webp')
    files = [f for f in os.listdir(UPLOADED_DIR) if f.lower().endswith(valid_extensions)]
    
    if len(files) == 0:
        print(f"Error: No nameplate image found in '{UPLOADED_DIR}/'. Please drop one .jpg, .jpeg, or .webp file here.")
        return None
    elif len(files) > 1:
        print(f"Error: Multiple images found in '{UPLOADED_DIR}/': {files}. Please keep only ONE active machine nameplate image at a time.")
        return None
        
    return os.path.join(UPLOADED_DIR, files[0])

def extract_nameplate_info(image_path=None):
    if not image_path:
        image_path = get_active_nameplate_image()
        if not image_path:
            return None

    if not os.path.exists(image_path):
        print(f"Error: File not found at {image_path}")
        return None

    print(f"Processing image with PaddleOCR: {image_path}...")
    
    ocr = PaddleOCR(use_textline_orientation=True, lang='en')
    result = ocr.ocr(image_path)
    
    extracted_lines = []
    confidences = []
    
    skip_keywords = [
        "REDUCE RISK", "TOUCH", "WEAR", "PLUG", "GUARD", "RIVING", 
        "REACH", "PUSH", "KICKBACK", "FREEHAND", "CLOTHING", "WET", 
        "CHILDREN", "INTERTEK", "PARTS LIST", "SUPRT", "S/N", "TURED",
        "WARNING", "UI", "ENTANGLED", "HAIR", "SLEEVES", "LETHAL", "DISCONNECT"
    ]

    if result:
        for res in result:
            if isinstance(res, dict) and "rec_texts" in res:
                texts = res.get("rec_texts", [])
                scores = res.get("rec_scores", [])
                for text, prob in zip(texts, scores):
                    clean_text = text.strip()
                    if re.match(r'^\d+\.', clean_text):
                        continue
                    if any(kw in clean_text.upper() for kw in skip_keywords):
                        continue
                    extracted_lines.append(clean_text)
                    confidences.append(prob)
            elif isinstance(res, list):
                for line in res:
                    if len(line) >= 2 and isinstance(line[1], (list, tuple)) and len(line[1]) >= 2:
                        text = line[1][0]
                        prob = line[1][1]
                    else:
                        continue
                    clean_text = text.strip()
                    if re.match(r'^\d+\.', clean_text):
                        continue
                    if any(kw in clean_text.upper() for kw in skip_keywords):
                        continue
                    extracted_lines.append(clean_text)
                    confidences.append(prob)

    avg_confidence = (sum(confidences) / len(confidences) * 100) if confidences else 0.0
    clean_text = "\n".join(extracted_lines)

    return {
        "image_file": image_path,
        "raw_text": clean_text,
        "ocr_confidence": round(avg_confidence, 2),
        "requires_human_review": avg_confidence < 80.0
    }

if __name__ == "__main__":
    result = extract_nameplate_info()
    if result:
        print(f"\n--- Nameplate OCR Extraction Result ({result['image_fileফাই']}) ---")
        print(f"Confidence: {result['ocr_confidence']}%")
        print(f"Human Review Flag: {result['requires_human_review']}")
        print(f"Extracted Specs:\n{result['raw_text']}\n")