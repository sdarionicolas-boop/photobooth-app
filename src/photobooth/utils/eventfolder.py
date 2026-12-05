"""
One folder per event: "<phrase> <date>" with the subfolders "Originales" (as the camera took them, no frame) and
"Con marco" (the finished pictures with frame, phrase and date). Every picture is copied there the moment it is made,
so if the program closes, the PC shuts down or a print is interrupted, everything taken so far is already safe.
"""

import logging
import re
import shutil
from pathlib import Path

from .framedesign import event_date, picture_text

logger = logging.getLogger(__name__)

ORIGINALS = "Originales"
FRAMED = "Con marco"
DISCARDED = "Descartadas"
POINTER_FILE = Path("media", "evento_actual.txt")  # tells the event panel which folder is in use

_FORBIDDEN = re.compile(r'[<>:"/\|?*\x00-\x1f]')


def folder_name(phrase: str, date: str) -> str:
    """'MIS XV LUCIA' + '5/12/26' -> 'MIS XV LUCIA 5-12-26' (Windows does not allow / in names)."""
    name = _FORBIDDEN.sub("-", f"{phrase.strip()} {date.strip()}")
    return re.sub(r"\s+", " ", name).strip(" .") or "Evento"


def base_directory(config) -> Path:
    configured = (config.uisettings.EVENTS_DIRECTORY or "").strip()
    return Path(configured).expanduser() if configured else Path.home() / "Documents" / "Fotos Espejo"


def event_directory(config) -> Path:
    # the event phrase (not the text printed on the pictures) names the folder
    phrase = (config.uisettings.FRONTPAGE_TITLE or picture_text(config)).strip()
    return base_directory(config) / folder_name(phrase, event_date(config))


def _copy_once(source: Path, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / source.name
    if not target.exists():
        shutil.copy2(source, target)


def save_item(item, config) -> None:
    """Copy what this mediaitem made into the event folder. Never raises: a full disk or a locked folder must not
    break taking pictures (the originals are always kept in media/ as well)."""
    try:
        event = event_directory(config)
        if item.captured_original and Path(item.captured_original).is_file():
            _copy_once(Path(item.captured_original), event / ORIGINALS)
        if item.show_in_gallery and Path(item.processed).is_file():
            _copy_once(Path(item.processed), event / FRAMED)
        write_pointer(event)
    except Exception:
        logger.exception("could not copy the picture to the event folder")


def write_pointer(event: Path) -> None:
    try:
        POINTER_FILE.parent.mkdir(parents=True, exist_ok=True)
        POINTER_FILE.write_text(str(event), encoding="utf-8")
    except Exception:
        logger.exception("could not write the event pointer file")


def prepare(config) -> Path | None:
    """Create the event folder (with both subfolders) and point the event panel to it. Never raises."""
    try:
        event = event_directory(config)
        (event / ORIGINALS).mkdir(parents=True, exist_ok=True)
        (event / FRAMED).mkdir(parents=True, exist_ok=True)
        write_pointer(event)
        return event
    except Exception:
        logger.exception("could not prepare the event folder")
        return None


def discard_items(items, config) -> int:
    """The operator chose "Repetir": move the copies of these items out of 'Originales' and 'Con marco' into
    'Descartadas' (never deleted, nothing is lost, but they are not mixed with the good ones). Returns the number of files moved."""
    moved = 0
    event = event_directory(config)
    target = event / DISCARDED
    for item in items:
        for subfolder, source in ((ORIGINALS, item.captured_original), (FRAMED, item.processed)):
            if not source:
                continue
            copy = event / subfolder / Path(source).name
            try:
                if copy.is_file():
                    target.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(copy), str(target / copy.name))
                    moved += 1
            except Exception:
                logger.exception(f"could not move {copy} to the discarded folder")
    return moved
