"""Pipeline C's demo page: upload, result page, JSON download and page previews."""

import json
import zlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moonwalkers.pipelines.c.demo import _page_number, create_app, is_web_url
from moonwalkers.pipelines.c.render import encode_png

HEADER = "REF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
COVER = "COPYRIGHT © SEPTEMBER, 2023 BY GRIZZLY INDUSTRIAL, INC., REVISED DECEMBER, 2023\r\n"
PARTS = HEADER + "63 PT33901063 QUILL 55 PT33901055 DEPTH COLLAR\r\n T33901 Main Parts List"


def client(pages: list[str]) -> TestClient:
    return TestClient(create_app(read_pages=lambda _path: pages))


def upload(c: TestClient, name: str = "manual.pdf", input_type: str = "schematic"):
    return c.post(
        "/run",
        files=[("files", (name, b"%PDF-1.4 stand-in", "application/pdf"))],
        data={"input_type": input_type},
    )


def test_home_page_has_the_upload_form() -> None:
    page = client([]).get("/")
    assert page.status_code == 200
    assert 'action="/run"' in page.text and 'type="file"' in page.text


def test_an_upload_shows_the_machine_and_its_parts() -> None:
    page = upload(client([COVER, PARTS]))
    assert page.status_code == 200
    assert "Grizzly Industrial, Inc." in page.text and "T33901" in page.text
    assert "PT33901063" in page.text and "QUILL" in page.text
    assert "PDF p. 2, T33901 Main Parts List" in page.text
    assert "/preview/" in page.text and "2.png" in page.text
    assert page.text.index("PT33901055") < page.text.index("PT33901063")  # sorted by ref


def test_a_file_that_is_not_a_pdf_is_reported() -> None:
    page = upload(client([COVER, PARTS]), name="layout.png", input_type="layout_drawing")
    assert "No machine identified." in page.text
    assert "Pipeline C reads PDF files only" in page.text


def test_an_unknown_input_type_is_refused() -> None:
    assert upload(client([]), input_type="video").status_code == 400


def test_the_result_downloads_as_json() -> None:
    c = client([COVER, PARTS])
    page = upload(c)
    run_id = page.text.split("/result/")[1].split(".json")[0]
    download = c.get(f"/result/{run_id}.json")
    result = json.loads(download.text)
    assert result["pipeline"] == "C" and result["identity"]["model"] == "T33901"
    assert {f["key"] for f in result["facts"]} == {"part_63", "part_55"}


def test_unknown_runs_are_not_found() -> None:
    c = client([])
    assert c.get("/result/nope.json").status_code == 404
    assert c.get("/preview/nope/src-1/1.png").status_code == 404


def test_the_form_offers_the_read_modes_and_a_model() -> None:
    page = client([]).get("/").text
    assert 'name="mode"' in page and 'name="model"' in page
    assert all(f'value="{mode}"' in page for mode in ("auto", "text", "ocr"))


def test_an_upload_can_ask_for_one_model_and_a_mode() -> None:
    t33902 = HEADER + "63 PT33902063 QUILL\r\n T33902 Main Parts List"
    c = client([COVER, PARTS, t33902])
    page = c.post(
        "/run",
        files=[("files", ("manual.pdf", b"%PDF-1.4 stand-in", "application/pdf"))],
        data={"input_type": "schematic", "mode": "ocr", "model": "T33902"},
    )
    assert page.status_code == 200
    assert "PT33902063" in page.text and "PT33901063" not in page.text
    assert "no OCR engine is installed" in page.text  # the demo has no engine yet


def test_an_unknown_mode_is_refused() -> None:
    page = client([]).post(
        "/run",
        files=[("files", ("manual.pdf", b"%PDF", "application/pdf"))],
        data={"mode": "fast"},
    )
    assert page.status_code == 400


def test_page_numbers_are_read_from_locators() -> None:
    assert _page_number("PDF p. 49, T33901 Main Parts List") == 49
    assert _page_number("PDF p. 49 (OCR), T33901 Main Parts List") == 49
    assert _page_number("PDF p. 7") == 7
    assert _page_number("p. 3") is None and _page_number(None) is None


def test_encode_png_writes_a_valid_png() -> None:
    png = encode_png(bytes([255, 0, 0] * 4), 2, 2)  # 2 x 2 red
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    idat = png[png.index(b"IDAT") + 4 : png.index(b"IEND") - 8]
    assert zlib.decompress(idat) == (b"\x00" + bytes([255, 0, 0] * 2)) * 2


def test_a_real_pdf_page_previews_as_png(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(612, 792)
    path = tmp_path / "blank.pdf"
    pdf.save(path)
    pdf.close()
    c = TestClient(create_app(read_pages=lambda _path: [COVER + PARTS]))
    page = c.post("/run", files=[("files", ("blank.pdf", path.read_bytes(), "application/pdf"))])
    run_id = page.text.split("/result/")[1].split(".json")[0]
    preview = c.get(f"/preview/{run_id}/src-1/1.png")
    assert preview.status_code == 200 and preview.content.startswith(b"\x89PNG")
    assert c.get(f"/preview/{run_id}/src-1/9.png").status_code == 404  # no page 9


def run_page(c: TestClient, **data: str) -> str:
    page = c.post(
        "/run",
        files=[("files", ("manual.pdf", b"%PDF-1.4 stand-in", "application/pdf"))],
        data={"input_type": "schematic", **data},
    )
    assert page.status_code == 200
    return page.text


def test_the_summary_counts_pages_parts_and_issues() -> None:
    page = run_page(client([COVER, PARTS, "", COVER]), mode="text")
    assert "<span>Total pages</span><b>4</b>" in page
    assert "<span>Parts-list pages</span><b>p. 2</b>" in page
    assert "<span>Parts</span><b>2</b>" in page
    assert "<span>Mode</span><b>text</b>" in page
    assert "<span>Model asked for</span><b>none (the first found)</b>" in page
    assert "<li>manual.pdf: 4 pages · SHA-256 <code" in page
    assert "1 warning" in page  # p. 3 has almost no text


def test_the_parts_table_can_be_searched_and_filtered() -> None:
    page = run_page(client([COVER, PARTS]))
    assert 'id="q"' in page and 'id="pagefilter"' in page and 'id="ocronly"' in page
    assert '<option value="src-1:2">PDF p. 2</option>' in page
    assert 'data-page="src-1:2" data-ocr="0" data-search="63 pt33901063 quill"' in page
    assert '<td class="num">0.9</td>' in page


def test_parts_read_by_ocr_are_counted_and_badged() -> None:
    def fake_ocr(_path: Path, page: int) -> str:
        return PARTS

    c = TestClient(create_app(read_pages=lambda _path: [COVER, " "], ocr=fake_ocr))
    page = run_page(c, mode="auto")
    assert "<span>Read by OCR</span><b>2 parts · 1 page sent</b>" in page
    assert 'data-ocr="1"' in page and '<span class="badge">OCR</span>' in page
    assert '<td class="num">0.6</td>' in page


def test_the_issues_can_be_filtered_by_severity() -> None:
    page = run_page(client([COVER, PARTS, ""]))
    assert 'data-sev="all"' in page and 'data-sev="warning"' in page and 'data-sev="info"' in page
    assert 'data-severity="warning"' in page


def test_the_parts_download_as_csv() -> None:
    c = client([COVER, PARTS])
    run_id = run_page(c).split("/result/")[1].split(".json")[0]
    download = c.get(f"/result/{run_id}.csv")
    assert download.status_code == 200 and download.headers["content-type"].startswith("text/csv")
    lines = download.content.decode("utf-8-sig").splitlines()
    assert lines[0] == "ref,part_number,description,confidence,read_by,page,locator,drawing"
    assert (
        lines[1]
        == '55,PT33901055,DEPTH COLLAR,0.9,text layer,2,"PDF p. 2, T33901 Main Parts List",'
    )
    assert len(lines) == 3


GRIZZLY_URL = "https://cdn0.grizzly.com/manuals/t33901_m.pdf"


def test_each_citation_opens_the_uploaded_pdf_at_its_page() -> None:
    page = run_page(client([COVER, PARTS]))
    run_id = page.split("/result/")[1].split(".json")[0]
    assert f'href="/file/{run_id}/src-1.pdf#page=2"' in page
    assert "Downloaded from (as given)" not in page  # no URL given


def test_a_source_url_is_provenance_not_a_page_link() -> None:
    page = run_page(client([COVER, PARTS]), source_url=GRIZZLY_URL)
    assert f'Downloaded from (as given): <a href="{GRIZZLY_URL}"' in page
    assert "may be a newer revision" in page
    assert f"{GRIZZLY_URL}#page=" not in page  # citations link only to the copy that was read
    assert 'href="/file/' in page


def test_the_fingerprint_names_the_copy_that_was_read() -> None:
    import hashlib

    page = run_page(client([COVER, PARTS]))
    digest = hashlib.sha256(b"%PDF-1.4 stand-in").hexdigest()
    assert f'<code title="{digest}">{digest[:16]}…</code>' in page


def test_only_web_addresses_become_links() -> None:
    assert is_web_url(GRIZZLY_URL) and is_web_url("http://example.com/m.pdf")
    for bad in ("javascript:alert(1)", "file:///C:/m.pdf", "grizzly.com/m.pdf", "https://"):
        assert not is_web_url(bad)
    response = client([COVER, PARTS]).post(
        "/run",
        files=[("files", ("manual.pdf", b"%PDF", "application/pdf"))],
        data={"source_url": "javascript:alert(1)"},
    )
    assert response.status_code == 400


def test_the_uploaded_pdf_is_served_inline() -> None:
    c = client([COVER, PARTS])
    run_id = run_page(c).split("/result/")[1].split(".json")[0]
    pdf = c.get(f"/file/{run_id}/src-1.pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["content-disposition"].startswith("inline")
    assert pdf.content == b"%PDF-1.4 stand-in"
    assert c.get(f"/file/{run_id}/src-9.pdf").status_code == 404


def test_a_result_still_opens_after_the_demo_restarts(tmp_path: Path) -> None:
    before = TestClient(create_app(read_pages=lambda _path: [COVER, PARTS], workdir=tmp_path))
    run_id = run_page(before, source_url=GRIZZLY_URL).split("/result/")[1].split(".json")[0]
    after = TestClient(create_app(read_pages=lambda _path: [], workdir=tmp_path))  # a new start
    assert after.get(f"/file/{run_id}/src-1.pdf").content == b"%PDF-1.4 stand-in"
    assert json.loads(after.get(f"/result/{run_id}.json").text)["identity"]["model"] == "T33901"
    assert "55,PT33901055,DEPTH COLLAR" in after.get(f"/result/{run_id}.csv").content.decode(
        "utf-8-sig"
    )


def test_a_missing_result_gets_a_page_not_an_error_message(tmp_path: Path) -> None:
    c = TestClient(create_app(read_pages=lambda _path: [], workdir=tmp_path))
    for url in ("/file/0123abcd/src-1.pdf", "/result/0123abcd.json", "/file/ABCDEFGH/src-1.pdf"):
        page = c.get(url)
        assert page.status_code == 404
        assert "This result is no longer here" in page.text and 'href="/"' in page.text
    # a run id that is a path never reaches another folder
    assert c.get("/file/..%2F..%2Fx/src-1.pdf").status_code == 404


def test_each_part_links_to_its_callout_on_the_drawing() -> None:
    from moonwalkers.pipelines.c.drawings import PageWords, Word

    view = PageWords(3, 612, 792, (Word("T33901 Main", 60, 40, 60), Word("63", 257, 505, 12)))
    c = TestClient(
        create_app(read_pages=lambda _path: [COVER, PARTS, ""], read_words=lambda _path: [view])
    )
    page = run_page(c)
    run_id = page.split("/result/")[1].split(".json")[0]
    assert f'href="/callout/{run_id}/src-1/3.png?x=257&amp;y=505&amp;w=12"' in page
    assert ">p. 3, callout 63</a>" in page
    assert "<span>On the drawing</span><b>p. 3 · 1 of 2 parts</b>" in page
    assert '<span class="none">not found</span>' in page  # 55 is not on this drawing
    assert "/preview/" in page and "/3.png" in page  # the drawing's page is previewed too


def test_the_part_link_rings_the_part_where_the_callout_line_touches_it() -> None:
    from moonwalkers.pipelines.c.drawings import PageWords, Word

    view = PageWords(3, 612, 792, (Word("T33901 Main", 60, 40, 60), Word("63", 257, 505, 12)))
    c = TestClient(
        create_app(
            read_pages=lambda _path: [COVER, PARTS, ""],
            read_words=lambda _path: [view],
            read_lines=lambda _path, _page: [((250.0, 505.0), (237.8, 507.1))],
        )
    )
    page = run_page(c)
    run_id = page.split("/result/")[1].split(".json")[0]
    assert f"/callout/{run_id}/src-1/3.png?x=257&amp;y=505&amp;w=12&amp;tx=238&amp;ty=507" in page
    assert ">p. 3, callout 63 → part</a>" in page


def test_the_callout_picture_route(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(612, 792)
    path = tmp_path / "manual.pdf"
    pdf.save(path)
    pdf.close()
    c = TestClient(create_app(read_pages=lambda _path: [COVER + PARTS], workdir=tmp_path / "runs"))
    page = c.post("/run", files=[("files", ("manual.pdf", path.read_bytes(), "application/pdf"))])
    run_id = page.text.split("/result/")[1].split(".json")[0]
    picture = c.get(f"/callout/{run_id}/src-1/1.png?x=257&y=505&w=12")
    assert picture.status_code == 200 and picture.content.startswith(b"\x89PNG")
    with_tip = c.get(f"/callout/{run_id}/src-1/1.png?x=257&y=505&w=12&tx=238&ty=507")
    assert with_tip.status_code == 200 and with_tip.content != picture.content
    assert c.get(f"/callout/{run_id}/src-1/9.png?x=1&y=1").status_code == 404  # no page 9
