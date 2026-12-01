"""Pipeline C 0.6.0: the components labelled on a manual's wiring diagram. The stand-ins are laid
out as pypdfium2 reads the T33901 manual's PDF p. 46 (printed page 44, "Wiring Diagram"): each
label is stacked lines of text, such as "ON/OFF Switch" at (153.3, 506.5), "DKLD AN17" at
(152.3, 515.4) and "20A 125V" at (153.2, 523.6) (worklog 2026-11-30)."""

from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from moonwalkers.contracts.pipeline_result import InputType, PipelineResult, Source
from moonwalkers.pipelines.c.demo import create_app
from moonwalkers.pipelines.c.drawings import PageWords, Word
from moonwalkers.pipelines.c.pipeline import PartsListPipeline
from moonwalkers.pipelines.c.schematics import fact_key, find_wiring_pages, read_wiring_diagram

HEADER = "REF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
COVER = "COPYRIGHT © SEPTEMBER, 2023 BY GRIZZLY INDUSTRIAL, INC., REVISED DECEMBER, 2023\r\n"
PARTS = HEADER + "63 PT33901063 QUILL 55 PT33901055 DEPTH COLLAR\r\n T33901 Main Parts List"
WIRING_TEXT = "-44- Model T33901/T33902 (Mfd. Since 07/23)\r\nON/OFF Switch\r\nWiring Diagram"
WIRING = PageWords(
    3,
    612,
    792,
    (
        Word("Wiring", 253.3, 58.7, 71.7, 22.6),  # the title
        Word("Diagram", 347.3, 58.7, 92.1, 22.6),
        Word("ON/OFF Switch", 153.3, 506.5, 55.2, 6.1),
        Word("DKLD AN17", 152.3, 515.4, 36.9, 5.0),
        Word("20A 125V", 153.2, 523.6, 30.0, 5.1),
        Word("Run", 457.0, 197.7, 13.4, 5.8),
        Word("Capacitor", 457.0, 206.4, 33.8, 7.6),
        Word("CBB60", 456.9, 213.6, 24.7, 6.0),
        Word("65µF", 456.9, 222.7, 15.6, 6.5),
        Word("LED", 501.3, 701.9, 14.6, 5.7),
        Word("XINGZHEN 12V 3W", 501.2, 712.0, 62.8, 5.3),
        Word("120V MOTOR", 452.5, 310.6, 86.9, 10.7),
        Word("SWITCH BOX", 152.2, 641.8, 88.7, 10.7),  # an area, not a component
        Word("Ground", 315.6, 447.2, 25.8, 6.0),  # a wire
        Word("Model T33901/T33902 (Mfd. Since 07/23)", 462.4, 766.5, 201.9, 10.3),  # the footer
    ),
)


# --- the diagram's page and its labels -------------------------------------------------------
def test_the_wiring_diagram_is_the_page_titled_so() -> None:
    texts = ["SECTION 8: WIRING.......... 43", "Wiring Safety Instructions", WIRING_TEXT]
    assert find_wiring_pages(texts) == [3]  # a contents line or a heading with more is not it
    assert find_wiring_pages(["Electrical Diagram", "Schematic", "Electrical"]) == [1, 2]


def test_each_label_is_a_component_with_its_model_and_ratings() -> None:
    diagram = read_wiring_diagram(WIRING)
    named = {c.name: c.specs for c in diagram.components}
    assert named == {
        "ON/OFF Switch": ("DKLD AN17", "20A 125V"),
        "Run Capacitor": ("CBB60", "65µF"),  # two lines of name, then the ratings
        "LED": ("XINGZHEN 12V 3W",),  # no lowercase: the first line is the name
        "120V MOTOR": (),
    }
    assert diagram.enclosures == ("SWITCH BOX",)


def test_two_components_with_one_name_get_two_keys() -> None:
    taken: set[str] = set()
    assert fact_key("ON/OFF Switch", taken) == "electrical_on_off_switch"
    assert fact_key("ON/OFF Switch", taken) == "electrical_on_off_switch_2"
    assert fact_key("5-15 Plug", taken) == "electrical_5_15_plug"


# --- the pipeline ------------------------------------------------------------------------------
def run(texts: list[str]) -> PipelineResult:
    source = Source(
        source_id="src-manual",
        kind="file",
        input_type=InputType.SCHEMATIC,
        uri="manual.pdf",
        retrieved_at=datetime(2026, 11, 30, tzinfo=UTC),
    )
    pipeline = PartsListPipeline(
        read_pages=lambda _path: texts,
        data_dir=Path("data"),
        read_words=lambda _path: [PageWords(1, 612, 792, ()), PageWords(2, 612, 792, ()), WIRING],
        read_lines=lambda _path, _page: [],
        read_dashed=lambda _path, _page: [],
    )
    result = pipeline.run("job-1", [source])
    return PipelineResult.model_validate(result.model_dump())  # the contract still applies


def test_each_component_is_a_cited_fact_beside_the_parts() -> None:
    result = run([COVER, PARTS, WIRING_TEXT])
    switch = next(f for f in result.facts if f.key == "electrical_on_off_switch")
    assert switch.value == "ON/OFF Switch: DKLD AN17, 20A 125V" and switch.confidence == 0.9
    assert switch.citations[0].locator == "PDF p. 3, wiring diagram, label at (153, 515) pt"
    assert switch.citations[0].quote == "ON/OFF Switch DKLD AN17 20A 125V"
    assert next(f for f in result.facts if f.key == "electrical_120v_motor").value == "120V MOTOR"
    assert sum(f.key.startswith("part_") for f in result.facts) == 2
    (note,) = [i for i in result.issues if "labelled components read" in i.message]
    assert "4 labelled components read" in note.message and "SWITCH BOX" in note.message


def test_a_wiring_diagram_alone_still_gives_its_components() -> None:
    result = run(["", "", WIRING_TEXT])  # no parts list
    assert result.identity is None
    assert sum(f.key.startswith("electrical_") for f in result.facts) == 4
    (note,) = [i for i in result.issues if "No titled parts list" in i.message]
    assert (
        note.severity == "info"
        and "only the wiring diagrams and layout drawings were read" in note.message
    )


def test_the_demo_lists_the_components() -> None:
    c = TestClient(
        create_app(
            read_pages=lambda _path: [COVER, PARTS, WIRING_TEXT],
            read_words=lambda _path: [
                PageWords(1, 612, 792, ()),
                PageWords(2, 612, 792, ()),
                WIRING,
            ],
            read_lines=lambda _path, _page: [],
            read_dashed=lambda _path, _page: [],
        )
    )
    page = c.post(
        "/run", files=[("files", ("manual.pdf", b"%PDF-1.4 stand-in", "application/pdf"))]
    ).text
    assert 'Electrical components <span class="count">4</span>' in page
    assert "<td>ON/OFF Switch</td><td>DKLD AN17, 20A 125V</td>" in page
    assert 'Parts <span class="count">2</span>' in page  # components are not part rows
