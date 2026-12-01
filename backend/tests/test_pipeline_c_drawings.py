"""Pipeline C: each part's callout on the exploded view, and the callout's line to its part. The
pages here are short stand-ins laid out as pypdfium2 reads the T33901 manual's PDF p. 48 (the
T33901's exploded view, "T33901 Main") and p. 51 (the T33902's): callouts are text boxes with
positions, and their leaders straight lines (worklog 2026-11-17). Callout 63's leader on p. 48
runs from (248.4, 506.8) to (237.8, 507.1), where it touches the quill."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from moonwalkers.contracts.pipeline_result import InputType, PipelineResult, Source
from moonwalkers.pipelines.c.drawings import (
    Drawing,
    Line,
    PageWords,
    Word,
    find_drawing,
    find_leaders,
    read_pdf_lines,
    read_pdf_words,
)
from moonwalkers.pipelines.c.pipeline import PartsListPipeline
from moonwalkers.pipelines.c.render import callout_png, crop, ring

HEADER = "REF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
COVER = "COPYRIGHT © SEPTEMBER, 2023 BY GRIZZLY INDUSTRIAL, INC., REVISED DECEMBER, 2023\r\n"
PARTS = HEADER + "63 PT33901063 QUILL 70-14 PT33901070-14 LOCK NUT M4-.7\r\n T33901 Main Parts List"
FOOTER = Word("Model T33901/T33902 (Mfd. Since 07/23)", 300, 770, 180)


def drawing_page(page: int, title: str, callouts: dict[str, tuple[float, float]]) -> PageWords:
    words = [Word(title, 60, 40, 60), FOOTER]
    words += [Word(ref, x, y, 6 * len(ref)) for ref, (x, y) in callouts.items()]
    return PageWords(page, 612, 792, tuple(words))


T33901_VIEW = drawing_page(2, "T33901 Main", {"63": (257, 505), "70-14": (70, 584)})
T33902_VIEW = drawing_page(3, "T33902 Main", {"63": (207, 481), "70-14": (69, 568)})
TEXT_PAGE = PageWords(4, 612, 792, (Word("63 PT33901063 QUILL", 200, 100, 120), FOOTER))


# --- find_drawing --------------------------------------------------------------------------
def test_the_drawing_is_the_page_that_calls_out_the_parts() -> None:
    drawing = find_drawing([TEXT_PAGE, T33901_VIEW], "T33901", ["63", "70-14"])
    assert drawing is not None and drawing.page == 2 and drawing.title == "T33901 Main"
    assert drawing.callouts["63"] == Word("63", 257, 505, 12)
    assert drawing.unknown == () and drawing.twice == ()


def test_two_drawings_with_the_same_callouts_are_told_apart_by_their_title() -> None:
    for pages in ([T33901_VIEW, T33902_VIEW], [T33902_VIEW, T33901_VIEW]):
        assert find_drawing(pages, "T33901", ["63", "70-14"]).page == 2
        assert find_drawing(pages, "T33902", ["63", "70-14"]).page == 3


def test_the_running_footer_is_not_a_title() -> None:
    untitled = PageWords(5, 612, 792, (FOOTER, Word("63", 1, 1), Word("70-14", 2, 2)))
    assert find_drawing([untitled], "T33901", ["63", "70-14"]).title is None


def test_too_few_callouts_or_skipped_pages_are_not_a_drawing() -> None:
    assert find_drawing([T33901_VIEW], "T33901", ["63", "70-14", "1", "2", "3"]) is None
    assert find_drawing([T33901_VIEW], "T33901", ["63", "70-14"], skip=[2]) is None
    assert find_drawing([], "T33901", ["63"]) is None


def test_unknown_and_repeated_callouts_are_listed() -> None:
    page = drawing_page(2, "T33901 Main", {"63": (1, 1), "130": (2, 2)})
    page = PageWords(2, 612, 792, (*page.words, Word("63", 3, 3), Word("-46-", 4, 4)))
    drawing = find_drawing([page], "T33901", ["63", "70-14"])
    assert drawing.callouts["63"].x == 1  # the first one
    assert drawing.unknown == ("130",) and drawing.twice == ("63",)  # "-46-" is a page number


def test_the_pdf_word_reader_reads_text_boxes_with_positions(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(612, 792)
    path = tmp_path / "blank.pdf"
    pdf.save(path)
    pdf.close()
    assert read_pdf_words(path) == [PageWords(1, 612, 792, ())]


# --- find_leaders ------------------------------------------------------------------------------
QUILL_LEADER: Line = ((248.4, 506.8), (237.8, 507.1))  # from the "63" box's left edge, as on p. 48


def drawing_of(*callouts: Word) -> Drawing:
    return Drawing(48, 612, 792, "T33901 Main", {w.text: w for w in callouts}, (), ())


def test_a_leader_ends_where_it_touches_the_part() -> None:
    drawing = drawing_of(Word("63", 257, 505, 12, 10))
    assert find_leaders(drawing, [QUILL_LEADER]) == {"63": (237.8, 507.1)}
    # drawn either way round, and bent
    bent = ((237.8, 507.1), (240.0, 515.0), (250.0, 506.0))
    assert find_leaders(drawing, [QUILL_LEADER[::-1]]) == {"63": (237.8, 507.1)}
    assert find_leaders(drawing, [bent]) == {"63": (237.8, 507.1)}


def test_lines_that_are_not_leaders_are_left_alone() -> None:
    drawing = drawing_of(Word("63", 257, 505, 12, 10))
    far_away = ((100.0, 100.0), (120.0, 100.0))
    closed = ((249.0, 505.0), (240.0, 505.0), (240.0, 515.0), (249.0, 505.0))  # a shape
    passing_by = ((250.0, 498.0), (264.0, 498.0))  # both ends as close to the number
    assert find_leaders(drawing, [far_away, closed, passing_by]) == {}


def test_a_line_serves_only_the_nearest_callout() -> None:
    near, further = Word("62", 257, 505, 12, 10), Word("64", 257, 520, 12, 10)
    line = ((250.0, 506.0), (230.0, 506.0))
    assert find_leaders(drawing_of(near, further), [line]) == {"62": (230.0, 506.0)}


def test_the_pdf_line_reader_reads_straight_lines_from_the_top_left(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    raw = pdfium.raw
    pdf = pdfium.PdfDocument.new()
    page = pdf.new_page(612, 792)
    path_obj = raw.FPDFPageObj_CreateNewPath(248.4, 792 - 506.8)  # PDF y runs up from the bottom
    raw.FPDFPath_LineTo(path_obj, 237.8, 792 - 507.1)
    raw.FPDFPath_SetDrawMode(path_obj, raw.FPDF_FILLMODE_NONE, True)
    raw.FPDFPage_InsertObject(page.raw, path_obj)
    raw.FPDFPage_GenerateContent(page.raw)
    path = tmp_path / "leader.pdf"
    pdf.save(path)
    pdf.close()
    ((start, end),) = read_pdf_lines(path, 1)
    assert start == pytest.approx((248.4, 506.8), abs=0.01)
    assert end == pytest.approx((237.8, 507.1), abs=0.01)
    with pytest.raises(IndexError):
        read_pdf_lines(path, 2)


# --- the pipeline ----------------------------------------------------------------------------
def run(
    words: list[PageWords] | Exception, lines: list[Line] | Exception = (), **settings
) -> PipelineResult:
    def read_words(_path: Path) -> list[PageWords]:
        if isinstance(words, Exception):
            raise words
        return words

    def read_lines(_path: Path, _page: int) -> list[Line]:
        if isinstance(lines, Exception):
            raise lines
        return list(lines)

    source = Source(
        source_id="src-manual",
        kind="file",
        input_type=InputType.LAYOUT_DRAWING,
        uri="manual.pdf",
        retrieved_at=datetime(2026, 11, 17, tzinfo=UTC),
    )
    pipeline = PartsListPipeline(
        read_pages=lambda _path: [COVER, PARTS],
        data_dir=Path("data"),
        read_words=read_words,
        read_lines=read_lines,
        **{"read_dashed": lambda _path, _page: [], **settings},
    )
    result = pipeline.run("job-1", [source])
    return PipelineResult.model_validate(result.model_dump())  # the contract still applies


def test_each_part_also_cites_its_callout_on_the_drawing() -> None:
    view = drawing_page(3, "T33901 Main", {"63": (257, 505), "70-14": (70, 584)})
    result = run([PageWords(1, 612, 792, ()), PageWords(2, 612, 792, ()), view])
    quill = next(f for f in result.facts if f.key == "part_63")
    assert [c.locator for c in quill.citations] == [
        "PDF p. 2, T33901 Main Parts List",
        "PDF p. 3, exploded view, callout 63 at (257, 505) pt, 12 pt wide",
    ]
    assert quill.citations[1].quote == "63"
    assert any(
        "PDF p. 3 (T33901 Main): the exploded view calls out 2 of T33901's 2 parts" in i.message
        for i in result.issues
    )


def test_each_part_cites_where_its_callout_line_touches_it() -> None:
    view = drawing_page(3, "T33901 Main", {"63": (257, 505), "70-14": (70, 584)})
    blank = [PageWords(1, 612, 792, ()), PageWords(2, 612, 792, ())]
    result = run([*blank, view], lines=[((248.0, 505.0), (237.8, 507.1))])
    quill = next(f for f in result.facts if f.key == "part_63")
    assert quill.citations[1].locator == (
        "PDF p. 3, exploded view, callout 63 at (257, 505) pt, 12 pt wide, "
        "pointing to (238, 507) pt"
    )
    lock_nut = next(f for f in result.facts if f.key == "part_70_14")
    assert "pointing" not in lock_nut.citations[1].locator  # no line found: the callout only
    messages = [i.message for i in result.issues]
    assert any("1 of 2 callouts have a line to their part" in m for m in messages)
    assert any("no line was found from callouts 70-14" in m for m in messages)


def test_lines_that_cannot_be_read_keep_the_callouts() -> None:
    view = drawing_page(3, "T33901 Main", {"63": (257, 505), "70-14": (70, 584)})
    blank = [PageWords(1, 612, 792, ()), PageWords(2, 612, 792, ())]
    result = run([*blank, view], lines=RuntimeError("broken page"))
    assert all(len(f.citations) == 2 for f in result.facts)
    (note,) = [i for i in result.issues if "lines were not read" in i.message]
    assert note.severity == "info" and "RuntimeError: broken page" in note.message


def test_the_parts_list_page_itself_is_never_the_drawing() -> None:
    # p. 2 is the parts list; its own words must not count as callouts
    as_words = drawing_page(2, "T33901 Main", {"63": (1, 1), "70-14": (2, 2)})
    result = run([PageWords(1, 612, 792, ()), as_words])
    assert all(len(f.citations) == 1 for f in result.facts)
    assert any("No exploded view calling out T33901's parts" in i.message for i in result.issues)


def test_parts_missing_from_the_drawing_are_a_warning() -> None:
    only_63 = drawing_page(3, "T33901 Main", {"63": (257, 505), "130": (5, 5)})
    result = run([PageWords(1, 612, 792, ()), PageWords(2, 612, 792, ()), only_63])
    warnings = [i.message for i in result.issues if i.severity == "warning"]
    assert any("no callout for refs 70-14" in m for m in warnings)
    assert any("callouts 130 are not in T33901's parts list" in i.message for i in result.issues)
    lock_nut = next(f for f in result.facts if f.key == "part_70_14")
    assert len(lock_nut.citations) == 1


def test_a_drawing_that_cannot_be_read_is_only_noted() -> None:
    result = run(RuntimeError("broken PDF"))
    assert all(len(f.citations) == 1 for f in result.facts)
    (note,) = [i for i in result.issues if "drawings were not read" in i.message]
    assert note.severity == "info" and "RuntimeError: broken PDF" in note.message


# --- the ringed callout ------------------------------------------------------------------------
def test_a_ring_is_drawn_around_a_point_and_clipped_to_the_image() -> None:
    import numpy as np

    pixels = np.zeros((40, 40, 3), dtype=np.uint8)
    ring(pixels, 20, 20, radius=10, thickness=2)
    assert tuple(pixels[20, 30]) == (220, 38, 38)  # on the ring
    assert tuple(pixels[20, 20]) == (0, 0, 0)  # the centre stays clear
    ring(pixels, 0, 0, radius=50)  # off the image: no error


def test_a_crop_stays_inside_the_image() -> None:
    import numpy as np

    pixels = np.arange(100 * 80 * 3, dtype=np.uint32).reshape(80, 100, 3)
    assert crop(pixels, 50, 40, 20, 10).shape == (10, 20, 3)
    assert (crop(pixels, 0, 0, 20, 10) == pixels[:10, :20]).all()  # pushed in from the corner
    assert crop(pixels, 50, 40, 500, 500).shape == (80, 100, 3)  # never larger than the image


def test_the_callout_picture_is_a_png(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(72, 72)  # an inch square: 144 x 144 pixels at 144 dpi
    path = tmp_path / "drawing.pdf"
    pdf.save(path)
    pdf.close()
    png = callout_png(path, 1, 36, 36, text_width=24)
    assert png.startswith(b"\x89PNG")
    assert int.from_bytes(png[16:20], "big") == 144  # the width: the page, as the window is wider


def test_the_part_is_ringed_in_green_where_the_line_touches_it(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    import numpy as np

    pdf = pdfium.PdfDocument.new()
    pdf.new_page(72, 72)
    path = tmp_path / "drawing.pdf"
    pdf.save(path)
    pdf.close()
    png = callout_png(path, 1, 50, 36, text_width=12, tip=(20, 36))
    pixels = decode_png(png)
    assert (pixels == (22, 163, 74)).all(axis=2).any()  # the part's green ring
    assert (pixels == (220, 38, 38)).all(axis=2).any()  # the callout's red ring
    assert np.array_equal(pixels[72, 70], (255, 255, 255))  # between them, the page


def decode_png(png: bytes):
    """The RGB pixels of a PNG written by ``encode_png`` (8-bit RGB, filter 0, one IDAT)."""
    import zlib

    import numpy as np

    width, height = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
    start = png.index(b"IDAT") + 4
    length = int.from_bytes(png[start - 8 : start - 4], "big")
    rows = zlib.decompress(png[start : start + length])
    data = np.frombuffer(rows, dtype=np.uint8).reshape(height, 1 + width * 3)[:, 1:]
    return data.reshape(height, width, 3)
