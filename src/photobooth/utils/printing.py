"""
Printing for events: a picture becomes a 10x15 cm sheet (1200x1800 px) and goes to the Windows printer, in a queue of one
so sheets never pile up on the printer at once. Every print is written to "Impresiones.csv" in the event folder, so we
always know how many sheets were used (paper and ink cost money) and which pictures were printed.

  - 2:3 pictures (the photo frame) fill the sheet
  - 1:3 pictures (the photo strip) are printed twice side by side, to cut the sheet in half and hand out two strips
  - anything else is centered on a white sheet
"""

import csv
import logging
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from PIL import Image

from .eventfolder import event_directory

logger = logging.getLogger(__name__)

SHEET = (1200, 1800)  # 10x15 cm at 300 dpi
LOG_NAME = "Impresiones.csv"
SCRIPT = Path(__file__).with_name("print_image.ps1")

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="print")
_lock = threading.Lock()
_pending: dict[str, int] = {}  # copies queued but not finished yet, so a double click cannot print twice


class PrintRefused(Exception):
    """The print was not sent (limit reached, already printed...). The message is meant for the operator."""

    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason


def build_sheet(source: Path, target: Path) -> Path:
    """Lays the picture out on the 10x15 sheet."""
    with Image.open(source) as opened:
        picture = opened.convert("RGB")

    ratio = picture.width / picture.height
    sheet = Image.new("RGB", SHEET, "white")
    if abs(ratio - 2 / 3) < 0.03:
        sheet = picture.resize(SHEET, Image.Resampling.LANCZOS)
    elif abs(ratio - 1 / 3) < 0.03:
        half = picture.resize((SHEET[0] // 2, SHEET[1]), Image.Resampling.LANCZOS)
        sheet.paste(half, (0, 0))
        sheet.paste(half, (SHEET[0] // 2, 0))
    else:
        fitted = picture.copy()
        fitted.thumbnail(SHEET, Image.Resampling.LANCZOS)
        sheet.paste(fitted, ((SHEET[0] - fitted.width) // 2, (SHEET[1] - fitted.height) // 2))

    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target, "JPEG", quality=95, dpi=(300, 300))
    return target


# --- log ------------------------------------------------------------------------------------------------------------


def log_path(config) -> Path:
    return event_directory(config) / LOG_NAME


def _rows(config) -> list[dict]:
    path = log_path(config)
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _append(config, filename: str, copies: int, status: str, detail: str = "") -> None:
    path = log_path(config)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.is_file()
    with path.open("a", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        if new:
            writer.writerow(["hora", "archivo", "copias", "estado", "detalle"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), filename, copies, status, detail])


def sheets_printed(config) -> int:
    return sum(int(r["copias"]) for r in _rows(config) if r["estado"] == "ok")


def copies_printed(config, filename: str) -> int:
    return sum(int(r["copias"]) for r in _rows(config) if r["estado"] == "ok" and r["archivo"] == filename)


def status(config) -> dict:
    limit = int(getattr(config.uisettings, "PRINT_MAX_SHEETS", 0) or 0)
    printed = sheets_printed(config)
    rows = _rows(config)
    last = rows[-1] if rows else None
    return {
        "last": {"estado": last["estado"], "detalle": last["detalle"], "archivo": last["archivo"]} if last else None,
        "printer": (getattr(config.uisettings, "PRINTER_NAME", "") or "").strip() or "(predeterminada de Windows)",
        "sheets_printed": printed,
        "max_sheets": limit,
        "sheets_left": max(limit - printed, 0) if limit else None,
    }


# --- printing -------------------------------------------------------------------------------------------------------


def _send_to_printer(sheet: Path, copies: int, printer: str, to_file: str = "") -> None:
    """Hands the sheet to Windows. Raises if it did not work."""
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), "-File", str(sheet), "-Copies", str(copies)]
    if printer:
        command += ["-Printer", printer]
    if to_file:
        command += ["-ToFile", to_file]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)  # noqa: S603
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "the printer did not accept the job").strip()[:300])


def _job(config, picture: Path, sheet: Path, copies: int, printer: str) -> None:
    with _lock:
        try:
            build_sheet(picture, sheet)
            _send_to_printer(sheet, copies, printer)
            _append(config, picture.name, copies, "ok")
            logger.info(f"printed {picture.name} x{copies}")
        except Exception as exc:
            _append(config, picture.name, copies, "FALLO", str(exc).replace("\n", " "))
            logger.exception(f"printing {picture.name} failed")
        finally:
            _pending[picture.name] = max(_pending.get(picture.name, 0) - copies, 0)


def request_print(config, picture: Path, copies: int = 1, force: bool = False, wait: bool = False) -> dict:
    """Queues the print. Refuses (PrintRefused) when the sheet limit would be passed or the picture was already printed,
    unless force. With wait the call returns when the job is done (tests)."""
    copies = max(1, min(int(copies), 10))
    current = status(config)

    queued_total = sum(_pending.values())
    if current["max_sheets"] and current["sheets_printed"] + queued_total + copies > current["max_sheets"] and not force:
        raise PrintRefused("limit", f"Se alcanzó el tope de hojas ({current['max_sheets']}). Quedan {current['sheets_left']}.")

    already = copies_printed(config, picture.name) + _pending.get(picture.name, 0)
    if already and not force:
        raise PrintRefused("already_printed", f"Esta foto ya se imprimió {already} vez/veces.")

    printer = (getattr(config.uisettings, "PRINTER_NAME", "") or "").strip()
    sheet = Path("tmp", "print", f"{picture.stem}.jpg")
    _pending[picture.name] = _pending.get(picture.name, 0) + copies
    future = _executor.submit(_job, config, picture, sheet, copies, printer)
    if wait:
        future.result()
    return {"queued": True, "copies": copies}
