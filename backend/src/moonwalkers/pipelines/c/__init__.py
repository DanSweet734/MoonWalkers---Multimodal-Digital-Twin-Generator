"""Pipeline C: layout drawings + schematics (owner: Shankar Kiran Ragavender).

Version 0.4.0 reads a machine's parts lists from its manual (``pipeline.py``), from the PDF's
text layer, and by OCR (EasyOCR, ``ocr.py``) for pages with almost no text once EasyOCR is
installed; each part also cites its callout on the exploded view, and where the callout's line
touches the part (``drawings.py``). The PoC's
fixture, ``haas_ha5c.stub.json``, stays here for the tests
(``stub_pipelines()``, decision 0021).
"""

from ..base import Pipeline
from .ocr import easyocr_reader
from .pipeline import PartsListPipeline


def create_pipeline() -> Pipeline:
    return PartsListPipeline(mode="auto", ocr=easyocr_reader())
