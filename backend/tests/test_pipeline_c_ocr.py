"""Pipeline C's OCR adapter (EasyOCR). EasyOCR is never imported here: a fake module stands in
for it, so the tests need no install, no model weights and no network (CLAUDE.md)."""

import sys
import types
from datetime import UTC, datetime
from pathlib import Path

import pytest

from moonwalkers.contracts.pipeline_result import InputType, Source
from moonwalkers.pipelines import c
from moonwalkers.pipelines.c.ocr import boxes_to_text, easyocr_reader
from moonwalkers.pipelines.c.parts_list import read_parts_list_page
from moonwalkers.pipelines.c.pipeline import PartsListPipeline


def box(x: float, y: float, text: str, w: float = 60, h: float = 20, conf: float = 0.9):
    """An EasyOCR readtext item: four corners (clockwise from top left), text, confidence."""
    return ([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], text, conf)


# A parts-list page as EasyOCR might box it: two columns, shuffled, rows a few pixels uneven.
PAGE_BOXES = [
    box(700, 304, "55"),
    box(760, 302, "PT33901055"),
    box(880, 305, "DEPTH COLLAR"),
    box(100, 300, "1"),
    box(160, 301, "PT33901001"),
    box(280, 299, "V-BELT A-565"),
    box(100, 200, "REF"),
    box(160, 200, "PART #"),
    box(280, 200, "DESCRIPTION"),
    box(100, 352, "63"),
    box(160, 350, "PT33901063"),
    box(280, 351, "QUILL"),
    box(300, 900, "T33901 Main Parts List"),
]


def test_boxes_become_lines_in_reading_order() -> None:
    assert boxes_to_text(PAGE_BOXES).split("\r\n") == [
        "REF PART # DESCRIPTION",
        "1 PT33901001 V-BELT A-565 55 PT33901055 DEPTH COLLAR",
        "63 PT33901063 QUILL",
        "T33901 Main Parts List",
    ]


def test_an_ocr_page_reads_like_the_text_layer() -> None:
    page = read_parts_list_page(boxes_to_text(PAGE_BOXES))
    assert page is not None and page.title == "T33901 Main Parts List"
    assert [(r.ref, r.part_number, r.description) for r in page.rows] == [
        ("1", "PT33901001", "V-BELT A-565"),
        ("55", "PT33901055", "DEPTH COLLAR"),
        ("63", "PT33901063", "QUILL"),
    ]
    assert page.printed_part_numbers == 3


def test_no_boxes_or_blank_words_give_no_text() -> None:
    assert boxes_to_text([]) == ""
    assert boxes_to_text([box(0, 0, "  ")]) == ""


class FakeEasyOcr(types.ModuleType):
    """Stands in for the easyocr module: records the Readers made and the images read."""

    def __init__(self, boxes):
        super().__init__("easyocr")
        self.made: list[dict] = []
        self.images: list[bytes] = []
        fake = self

        class Reader:
            def __init__(self, languages, gpu):
                fake.made.append({"languages": languages, "gpu": gpu})

            def readtext(self, image):
                fake.images.append(image)
                return boxes

        self.Reader = Reader


@pytest.fixture
def two_page_pdf(tmp_path: Path) -> Path:
    pdfium = pytest.importorskip("pypdfium2")
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(72, 72)  # one inch square: 300 x 300 pixels at 300 dpi
    pdf.new_page(72, 72)
    path = tmp_path / "scan.pdf"
    pdf.save(path)
    pdf.close()
    return path


def test_the_reader_renders_the_page_and_loads_easyocr_once(
    monkeypatch: pytest.MonkeyPatch, two_page_pdf: Path
) -> None:
    fake = FakeEasyOcr(PAGE_BOXES)
    monkeypatch.setitem(sys.modules, "easyocr", fake)
    read = easyocr_reader()
    assert fake.made == []  # nothing loads until a page is read
    assert read(two_page_pdf, 1).startswith("REF PART # DESCRIPTION")
    read(two_page_pdf, 2)
    assert fake.made == [{"languages": ["en"], "gpu": False}]
    assert all(image.startswith(b"\x89PNG") for image in fake.images)
    assert len(fake.images) == 2


def test_a_page_past_the_end_is_a_value_error(
    monkeypatch: pytest.MonkeyPatch, two_page_pdf: Path
) -> None:
    monkeypatch.setitem(sys.modules, "easyocr", FakeEasyOcr([]))
    with pytest.raises(ValueError, match="page 3 of 2"):
        easyocr_reader()(two_page_pdf, 3)


def test_without_easyocr_the_pipeline_says_it_is_not_installed(
    monkeypatch: pytest.MonkeyPatch, two_page_pdf: Path
) -> None:
    monkeypatch.setitem(sys.modules, "easyocr", None)  # import easyocr raises ImportError
    source = Source(
        source_id="src-scan",
        kind="file",
        input_type=InputType.LAYOUT_DRAWING,
        uri=two_page_pdf.name,
        title=two_page_pdf.name,
        retrieved_at=datetime(2026, 11, 16, tzinfo=UTC),
    )
    pipeline = PartsListPipeline(data_dir=two_page_pdf.parent, ocr=easyocr_reader())
    result = pipeline.run("job-1", [source])
    (warning,) = [i.message for i in result.issues if "almost no text" in i.message]
    assert "PDF pp. 1, 2" in warning and "the OCR engine is not installed" in warning


def test_a_scanned_page_read_through_easyocr_gives_ocr_facts(
    monkeypatch: pytest.MonkeyPatch, two_page_pdf: Path
) -> None:
    monkeypatch.setitem(sys.modules, "easyocr", FakeEasyOcr(PAGE_BOXES))
    source = Source(
        source_id="src-scan",
        kind="file",
        input_type=InputType.LAYOUT_DRAWING,
        uri=two_page_pdf.name,
        retrieved_at=datetime(2026, 11, 16, tzinfo=UTC),
    )
    pipeline = PartsListPipeline(data_dir=two_page_pdf.parent, ocr=easyocr_reader())
    result = pipeline.run("job-1", [source])
    quill = next(f for f in result.facts if f.key == "part_63")
    assert quill.value == "PT33901063 QUILL" and quill.confidence == 0.6
    assert quill.citations[0].locator == "PDF p. 1 (OCR), T33901 Main Parts List"


def test_the_platforms_pipeline_c_has_easyocr_in_its_slot() -> None:
    pipeline = c.create_pipeline()
    assert isinstance(pipeline, PartsListPipeline) and pipeline._ocr is not None
