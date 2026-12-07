"""Printed catalog values read as SI numbers (decision 0044). The strings are the T33901 data
sheet's, as Pipeline D printed them (t33901_ds.pdf, pp. 1-2)."""

import math

import pytest

from moonwalkers.pipelines.d.cad.printed_values import (
    INCH_M,
    PrintedValueError,
    read_printed,
)


@pytest.mark.parametrize(
    ("text", "metres"),
    [
        ("18 in.", 18 * INCH_M),
        ("10-1/2 in.", 10.5 * INCH_M),
        ("3-1/8 in.", 3.125 * INCH_M),
        ("23-3/8 in.", 23.375 * INCH_M),
        ("1.85 in.", 1.85 * INCH_M),
        ("9/16 in.", 0.5625 * INCH_M),
        ("1-1/16 in.", 1.0625 * INCH_M),
        ("7 in", 7 * INCH_M),
        ('14"', 14 * INCH_M),
        ("650 mm", 0.65),
    ],
)
def test_one_length(text: str, metres: float) -> None:
    value = read_printed(text)
    assert value.unit == "m"
    assert value.pick() == pytest.approx(metres, rel=1e-12)


def test_a_list_of_three() -> None:
    value = read_printed("15 x 25-1/2 x 39 in.")
    assert [value.pick(i) for i in range(3)] == pytest.approx(
        [15 * INCH_M, 25.5 * INCH_M, 39 * INCH_M]
    )


def test_ranges_and_their_ends() -> None:
    height = read_printed("9-5/8 - 24 in.")
    assert height.pick(end="low") == pytest.approx(9.625 * INCH_M)
    assert height.pick(end="high") == pytest.approx(24 * INCH_M)
    chuck = read_printed("1/8 - 5/8 in.")
    assert len(chuck.items) == 1
    assert chuck.items[0] == pytest.approx((0.125 * INCH_M, 0.625 * INCH_M))
    tilt = read_printed("0 - 45 deg.")
    assert tilt.unit == "rad"
    assert tilt.pick(end="high") == pytest.approx(math.pi / 4)


def test_a_count_has_no_unit() -> None:
    value = read_printed("4")
    assert (value.unit, value.pick()) == ("1", 4.0)


def test_a_range_needs_an_end_and_a_number_cannot_give_one() -> None:
    with pytest.raises(PrintedValueError, match="range"):
        read_printed("9-5/8 - 24 in.").pick()
    with pytest.raises(PrintedValueError, match="not a range"):
        read_printed("18 in.").pick(end="low")
    with pytest.raises(PrintedValueError, match="item"):
        read_printed("18 x 10-1/2 in.").pick(2)


@pytest.mark.parametrize(
    "text",
    [
        "108 lbs.",  # masses are not read
        "340 - 2860 RPM",
        "120V, Single-Phase, 60 Hz",
        "Cardboard",
        "MT#2",
        "5-15",  # a plug type, not a mixed fraction
        "3/0 in.",
        "1 - 2 - 3 in.",
        "1.5",  # no unit, and not a whole count
        "650 nm",
        "",
    ],
)
def test_other_text_is_refused(text: str) -> None:
    with pytest.raises(PrintedValueError):
        read_printed(text)
