# src/pipelines/pipeline_a/pdf_parser.py
import pdfplumber
from bs4 import BeautifulSoup
import os
import re

UPLOADED_DIR = "data/uploadedds"

def get_active_datasheet():
    if not os.path.exists(UPLOADED_DIR):
        os.makedirs(UPLOADED_DIR, exist_ok=True)
        
    valid_extensions = ('.pdf', '.html', '.htm')
    files = [f for f in os.listdir(UPLOADED_DIR) if f.lower().endswith(valid_extensions)]
    
    if len(files) == 0:
        print(f"Error: No datasheet found in '{UPLOADED_DIR}/'. Please drop one .pdf or .html file here.")
        return None
    elif len(files) > 1:
        print(f"Error: Multiple datasheets found in '{UPLOADED_DIR}/': {files}. Please keep only ONE active datasheet at a time.")
        return None
        
    return os.path.join(UPLOADED_DIR, files[0])

def extract_brochure_specs(file_path=None):
    if not file_path:
        file_path = get_active_datasheet()
        if not file_path:
            return None

    if not os.path.exists(file_path):
        print(f"Error: File not found at {file_path}")
        return None

    print(f"Processing active datasheet: {file_path}...")
    
    ext = os.path.splitext(file_path)[1].lower()
    full_text = ""
    pages_count = 1

    if ext == '.pdf':
        all_pages_text = []
        with pdfplumber.open(file_path) as pdf:
            pages_count = len(pdf.pages)
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                if text:
                    cleaned_text = re.sub(r'\.{3,}', ' ', text)
                    cleaned_text = re.sub(r'[ \t]+', ' ', cleaned_text)
                    all_pages_text.append(f"\n=== PAGE {page_num} ===\n{cleaned_text}")
        full_text = "\n".join(all_pages_text)
        
    elif ext in ('.html', '.htm'):
        with open(file_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            text = soup.get_text()
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            full_text = '\n'.join(chunk for chunk in chunks if chunk)

    return {
        "file_path": file_path,
        "full_text": full_text,
        "pages_processed": pages_count
    }

if __name__ == "__main__":
    result = extract_brochure_specs()
    if result:
        print(f"\n--- Datasheet Extraction Result ({result['file_path']}) ---")
        print(result['full_text'][:1500] + ("...\n[truncated]" if len(result['full_text']) > 1500 else ""))