"""Pipeline C 0.7.0: a scanned exploded view, its callouts read by OCR with their positions.
EasyOCR is never imported: a fake module stands in for it (CLAUDE.md: no network, no weights).
On the T33901 manual's p. 48 rendered as a picture, EasyOCR read 141 of 151 callouts where they
are printed, and none wrong (worklog 2026-11-30)."""

import sys
import types
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moonwalkers.contracts.pipeline_result import InputType, PipelineResult, Source
from moonwalkers.pipelines.c.demo import create_app
from moonwalkers.pipelines.c.drawings import PageWords, Word
from moonwalkers.pipelines.c.ocr import (
    DRAWING_SETTINGS,
    EasyOcrEngine,
    boxes_to_words,
    easyocr_reader,
    easyocr_words,
)
from moonwalkers.pipelines.c.pipeline import PartsListPipeline

HEADER = "REF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
COVER = "COPYRIGHT © SEPTEMBER, 2023 BY GRIZZLY INDUSTRIAL, INC., REVISED DECEMBER, 2023\r\n"
PARTS = HEADER + "63 PT33901063 QUILL 70-14 PT33901070-14 LOCK NUT M4-.7\r\n T33901 Main Parts List"
SCAN_TEXT = "T33901 Main 63 70-14 (800) 523-4777"  # the drawing's page as OCR reads its text
SCAN_WORDS = PageWords(
    2,
    612,
    792,
    (
        Word("T33901 Main", 60, 40, 60, 12),
        Word("63", 257, 505, 10, 7),
        Word("70-14", 70, 584, 24, 7),
    ),
)


def box(x: float, y: float, text: str, w: float = 40, h: float = 20):
    return ([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], text, 0.9)


# --- the OCR adapter ---------------------------------------------------------------------------
def test_boxes_become_words_in_points() -> None:
    page = boxes_to_words([box(1050, 2090, "63"), box(0, 0, " ")], 48, 300 / 72, 2550, 3300)
    assert (page.page, page.width, page.height) == (48, 612, 792)
    (word,) = page.words
    assert word.text == "63"
    assert (word.x, word.y, word.width, word.height) == pytest.approx((256.8, 504, 9.6, 4.8))


class FakeEasyOcr(types.ModuleType):
    """Stands in for easyocr: counts the models made and records each readtext's settings."""

    def __init__(self, boxes):
        super().__init__("easyocr")
        self.made = 0
        self.settings: list[dict] = []
        fake = self

        class Reader:
            def __init__(self, languages, gpu):
                fake.made += 1

            def readtext(self, image, **settings):
                fake.settings.append(settings)
                return boxes

        self.Reader = Reader


def test_the_word_reader_reads_a_page_with_the_drawing_settings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(72, 72)  # 300 x 300 pixels at 300 dpi
    path = tmp_path / "scan.pdf"
    pdf.save(path)
    pdf.close()
    fake = FakeEasyOcr([box(150, 150, "63")])
    monkeypatch.setitem(sys.modules, "easyocr", fake)
    engine = EasyOcrEngine()
    read_words, read_text = easyocr_words(engine=engine), easyocr_reader(engine=engine)
    (word,) = read_words(path, 1).words
    assert word.text == "63" and word.x == pytest.approx(170 * 72 / 300)
    assert fake.settings == [DRAWING_SETTINGS]
    read_text(path, 1)
    assert fake.made == 1  # one model, shared by both readers
    with pytest.raises(ValueError):
        read_words(path, 2)  # past the end: an issue, not a crash


# --- the pipeline ------------------------------------------------------------------------------
def run(mode: str = "auto", words: PageWords | Exception = SCAN_WORDS) -> PipelineResult:
    """A manual whose p. 2, its exploded view, is a scan: no text layer."""

    def ocr_words(_path: Path, page: int) -> PageWords:
        if isinstance(words, Exception):
            raise words
        assert page == 2  # only the scan whose OCR'd text holds the references
        return words

    source = Source(
        source_id="src-manual",
        kind="file",
        input_type=InputType.LAYOUT_DRAWING,
        uri="manual.pdf",
        retrieved_at=datetime(2026, 11, 30, tzinfo=UTC),
    )
    pipeline = PartsListPipeline(
        read_pages=lambda _path: [COVER, "", PARTS],
        data_dir=Path("data"),
        mode=mode,
        ocr=lambda _path, page: SCAN_TEXT if page == 2 else "",
        ocr_words=ocr_words,
        read_words=lambda _path: [PageWords(p, 612, 792, ()) for p in (1, 2, 3)],
        read_lines=lambda _path, _page: [],
        read_dashed=lambda _path, _page: [],
    )
    result = pipeline.run("job-1", [source])
    return PipelineResult.model_validate(result.model_dump())  # the contract still applies


def test_a_scanned_exploded_view_is_read_by_ocr() -> None:
    result = run()
    quill = next(f for f in result.facts if f.key == "part_63")
    assert quill.citations[1].locator == (
        "PDF p. 2 (OCR), exploded view, callout 63 at (257, 505) pt, 10 pt wide"
    )
    messages = [i.message for i in result.issues]
    assert any("the exploded view is a scan; its callouts were read by OCR" in m for m in messages)
    assert not any("callouts have a line" in m for m in messages)  # a scan has no lines


def test_mode_text_never_reads_a_scan() -> None:
    result = run(mode="text")
    assert all(len(f.citations) == 1 for f in result.facts if f.key.startswith("part_"))
    assert any("(from the text layer)" in i.message for i in result.issues)


def test_a_failed_ocr_of_the_drawing_is_only_noted() -> None:
    result = run(words=RuntimeError("render failed"))
    assert all(len(f.citations) == 1 for f in result.facts if f.key.startswith("part_"))
    messages = [i.message for i in result.issues]
    assert any(
        "positions were not read by OCR (RuntimeError: render failed)" in m for m in messages
    )
    assert any("or by OCR of its scanned pages" in m for m in messages)


def test_the_demo_links_a_callout_read_by_ocr() -> None:
    c = TestClient(
        create_app(
            read_pages=lambda _path: [COVER, "", PARTS],
            ocr=lambda _path, page: SCAN_TEXT if page == 2 else "",
            ocr_words=lambda _path, _page: SCAN_WORDS,
            read_words=lambda _path: [PageWords(p, 612, 792, ()) for p in (1, 2, 3)],
            read_lines=lambda _path, _page: [],
            read_dashed=lambda _path, _page: [],
        )
    )
    page = c.post(
        "/run", files=[("files", ("manual.pdf", b"%PDF-1.4 stand-in", "application/pdf"))]
    ).text
    assert ">p. 2, callout 63</a>" in page
