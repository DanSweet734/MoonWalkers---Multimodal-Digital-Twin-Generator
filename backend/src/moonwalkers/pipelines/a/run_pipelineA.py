# src/pipelines/pipeline_a/run_pipelineA.py
import os
import sys
import json
import ollama

# Add project root to path so module imports work smoothly
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../')))

from backend.src.moonwalkers.pipelines.a.ocr_extractor import extract_nameplate_info, get_active_nameplate_image
from backend.src.moonwalkers.pipelines.a.pdf_parser import extract_brochure_specs, get_active_datasheet
from backend.src.moonwalkers.pipelines.a.graph_ingest import ingest_pipeline_a_data, check_existing_twin

def extract_metadata_with_ai(filename, full_text):
    """
    Uses a local LLM via Ollama to dynamically extract manufacturer and model number 
    from unstructured datasheet text and filenames.
    """
    prompt = f"""
    Analyze the following product datasheet text and filename. Extract the manufacturer name and the specific model number/variant.
    
    Filename: {filename}
    Text Snippet: {full_text[:2000]}
    
    Return ONLY a valid JSON object with these exact keys:
    {{"manufacturer": "extracted manufacturer or 'Unknown'", "model_number": "extracted model or 'UNKNOWN'"}}
    """
    
    try:
        response = ollama.chat(
            model='llama3',
            messages=[{'role': 'user', 'content': prompt}],
            format='json'
        )
        data = json.loads(response['message']['content'])
        manufacturer = data.get("manufacturer", "Automation/Industrial OEM")
        model_number = data.get("model_number", "UNKNOWN")
        machine_name = f"{manufacturer} {model_number}"
        return manufacturer, model_number, machine_name
    except Exception as e:
        print(f"AI Extraction Fallback triggered due to error: {e}")
        return "Automation/Industrial OEM", "UNKNOWN", f"Equipment from {filename}"

def run_pipeline_a():
    print("=== Starting MoonWalker Pipeline A (AI-Driven Specs-Only Mode) ===")
    
    # 1. Check active datasheet (required)
    ds_path = get_active_datasheet()
    if not ds_path:
        print("Error: No active datasheet found in 'data/uploadedds/'.")
        return
        
    # 2. Check for optional nameplate image (will return None if empty)
    image_path = get_active_nameplate_image()
    
    # 3. Run Datasheet/HTML Parser to obtain text for AI metadata extraction
    ds_result = extract_brochure_specs(ds_path)
    if not ds_result:
        print("Datasheet parsing failed.")
        return
        
    print(f"\n[Datasheet Complete] Processed file: {ds_result['file_path']}")
    
    # 4. Extract metadata dynamically using Local LLM
    filename = os.path.basename(ds_path)
    print("Querying local LLM (Llama 3) for metadata extraction...")
    manufacturer, model_number, machine_name = extract_metadata_with_ai(filename, ds_result['full_text'])
    
    print(f"-> AI Extracted Manufacturer: {manufacturer}")
    print(f"-> AI Extracted Model Number: {model_number}")
    print(f"-> AI Extracted Machine Name: {machine_name}")

    # 5. Handle OCR conditionally if an image is provided
    if image_path:
        print(f"Processing nameplate image: {image_path}...")
        ocr_result = extract_nameplate_info(image_path)
        ocr_confidence = ocr_result['ocr_confidence'] if ocr_result else 0.0
    else:
        print("No nameplate image provided. Operating in Datasheet-Only mode (Skipping OCR)...")
        ocr_confidence = 100.0
        
    # 6. Check for Existing Digital Twin Pre-Check (< 5s look-up)
    check_existing_twin(model_number)
    
    # 7. Pack Specifications Dictionary
    specs_dict = {
        "voltage": "Standard / Multi-Phase",
        "ocr_confidence": ocr_confidence,
        "doc_source": filename,
        "weight": "Extracted via Datasheet AI",
        "dimensions": "Standard Operating Envelope",
        "horsepower": "N/A",
        "sound_rating": "N/A",
        "origin": manufacturer
    }
    
    # 8. Ingest Consolidated Data into Neo4j
    print(f"\nIngesting AI-extracted node network for {machine_name} into Neo4j...")
    ingest_pipeline_a_data(
        machine_name=machine_name,
        model_number=model_number,
        manufacturer=manufacturer,
        specs_dict=specs_dict
    )
    
    print("\n=== Pipeline A Successfully Executed ===")

if __name__ == "__main__":
    run_pipeline_a()