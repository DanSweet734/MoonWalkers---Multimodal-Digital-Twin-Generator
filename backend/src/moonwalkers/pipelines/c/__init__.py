"""Pipeline C: layout drawings + schematics (owner: Shankar Kiran Ragavender).

Version 0.9.0 reads a machine's parts lists from its manual (``pipeline.py``), from the PDF's
text layer, and by OCR (EasyOCR, ``ocr.py``) for pages with almost no text once EasyOCR is
installed; each part also cites its callout on the exploded view, and where the callout's line
touches the part; sub-assemblies drawn in dashed boxes become facts too (``drawings.py``), and
so do the components labelled on its wiring diagram (``schematics.py``); a scanned exploded
view's callouts are read by OCR; a machine layout drawing's named dimensions are facts in
metres (``dimensions.py``). The PoC's fixture, ``haas_ha5c.stub.json``, stays here for the
tests (``stub_pipelines()``, decision 0021).
"""

from ..base import Pipeline
from .ocr import EasyOcrEngine, easyocr_reader, easyocr_words
from .pipeline import PartsListPipeline


def create_pipeline() -> Pipeline:
    engine = EasyOcrEngine()  # one model for the pages' text and the drawings' words
    return PartsListPipeline(
        mode="auto", ocr=easyocr_reader(engine=engine), ocr_words=easyocr_words(engine=engine)
    )
