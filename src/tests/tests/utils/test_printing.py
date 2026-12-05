import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from PIL import Image

from photobooth.utils import printing


def _config(max_sheets=0, title=None):
    ui = SimpleNamespace(
        FRONTPAGE_TITLE=title or f"PRUEBA {uuid.uuid4().hex[:8]}",  # every test gets its own event folder
        STRIP_TEXT="",
        EVENT_DATE="5/12/26",
        EVENTS_DIRECTORY="",
        PRINTER_NAME="",
        PRINT_MAX_SHEETS=max_sheets,
    )
    return SimpleNamespace(uisettings=ui)


def _picture(tmp_path: Path, size: tuple[int, int], color="red") -> Path:
    path = tmp_path / f"{uuid.uuid4().hex}.jpg"
    Image.new("RGB", size, color).save(path)
    return path


def test_two_by_three_picture_fills_the_sheet(tmp_path: Path):
    sheet = printing.build_sheet(_picture(tmp_path, (800, 1200)), tmp_path / "s.jpg")
    with Image.open(sheet) as image:
        assert image.size == printing.SHEET
        assert image.getpixel((5, 5)) == pytest.approx((255, 0, 0), abs=12)
        assert image.getpixel((printing.SHEET[0] - 5, printing.SHEET[1] - 5)) == pytest.approx((255, 0, 0), abs=12)


def test_strip_is_printed_twice_side_by_side(tmp_path: Path):
    strip = Image.new("RGB", (600, 1800), "white")
    strip.paste("blue", (0, 0, 600, 100))
    path = tmp_path / "strip.jpg"
    strip.save(path)

    with Image.open(printing.build_sheet(path, tmp_path / "s.jpg")) as sheet:
        assert sheet.size == printing.SHEET
        left, right = sheet.getpixel((300, 40)), sheet.getpixel((900, 40))
        assert left == pytest.approx((0, 0, 255), abs=20) and right == pytest.approx((0, 0, 255), abs=20)


def test_other_ratios_are_centered_on_white(tmp_path: Path):
    with Image.open(printing.build_sheet(_picture(tmp_path, (1000, 1000)), tmp_path / "s.jpg")) as sheet:
        assert sheet.getpixel((5, 5)) == (255, 255, 255)
        assert sheet.getpixel((600, 900)) == pytest.approx((255, 0, 0), abs=12)


def test_print_is_logged_counted_and_not_repeated_without_force(tmp_path: Path):
    config = _config()
    picture = _picture(tmp_path, (800, 1200))

    with patch.object(printing, "_send_to_printer") as send:
        printing.request_print(config, picture, copies=2, wait=True)
        send.assert_called_once()
        assert send.call_args.args[1] == 2

        assert printing.copies_printed(config, picture.name) == 2
        assert printing.status(config)["sheets_printed"] == 2

        with pytest.raises(printing.PrintRefused) as refused:
            printing.request_print(config, picture, copies=1, wait=True)
        assert refused.value.reason == "already_printed"
        assert send.call_count == 1  # nothing was sent

        printing.request_print(config, picture, copies=1, force=True, wait=True)
        assert printing.sheets_printed(config) == 3


def test_sheet_limit_stops_printing_unless_forced(tmp_path: Path):
    config = _config(max_sheets=2)
    first, second = _picture(tmp_path, (800, 1200)), _picture(tmp_path, (800, 1200))

    with patch.object(printing, "_send_to_printer"):
        printing.request_print(config, first, copies=2, wait=True)
        assert printing.status(config)["sheets_left"] == 0
        with pytest.raises(printing.PrintRefused) as refused:
            printing.request_print(config, second, copies=1, wait=True)
        assert refused.value.reason == "limit"
        printing.request_print(config, second, copies=1, force=True, wait=True)


def test_a_failed_print_is_logged_and_does_not_count(tmp_path: Path):
    config = _config()
    picture = _picture(tmp_path, (800, 1200))

    with patch.object(printing, "_send_to_printer", side_effect=RuntimeError("sin papel")):
        printing.request_print(config, picture, copies=1, wait=True)

    assert printing.sheets_printed(config) == 0
    assert "FALLO" in printing.log_path(config).read_text(encoding="utf-8-sig")
    # a failed print can be tried again without confirmation
    with patch.object(printing, "_send_to_printer"):
        printing.request_print(config, picture, copies=1, wait=True)
    assert printing.sheets_printed(config) == 1
