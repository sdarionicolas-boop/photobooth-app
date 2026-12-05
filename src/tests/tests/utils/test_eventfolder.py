from pathlib import Path
from types import SimpleNamespace

from photobooth.utils import eventfolder

_real_base_directory = eventfolder.base_directory  # the shared test setup swaps it for a temp folder


def _config(tmp_path: Path, title="MIS XV LUCIA♥", date="5/12/26"):
    ui = SimpleNamespace(FRONTPAGE_TITLE=title, STRIP_TEXT="", EVENT_DATE=date, EVENTS_DIRECTORY=str(tmp_path))
    return SimpleNamespace(uisettings=ui)


def _item(tmp_path: Path, show_in_gallery: bool, original: bool):
    processed = tmp_path / "src" / "p.jpg"
    processed.parent.mkdir(exist_ok=True)
    processed.write_bytes(b"framed")
    captured = None
    if original:
        captured = tmp_path / "src" / "o.jpg"
        captured.write_bytes(b"raw")
    return SimpleNamespace(processed=processed, captured_original=captured, show_in_gallery=show_in_gallery)


def test_folder_name_has_phrase_and_date_without_slashes():
    assert eventfolder.folder_name("MIS XV LUCIA", "5/12/26") == "MIS XV LUCIA 5-12-26"
    assert "/" not in eventfolder.folder_name('a:b?"c', "1/1/26")


def test_single_photo_goes_to_both_subfolders(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(eventfolder, "base_directory", _real_base_directory)
    cfg = _config(tmp_path / "out")
    eventfolder.save_item(_item(tmp_path, True, True), cfg)
    event = tmp_path / "out" / "MIS XV LUCIA♥ 5-12-26"
    assert (event / "Originales" / "o.jpg").read_bytes() == b"raw"
    assert (event / "Con marco" / "p.jpg").read_bytes() == b"framed"
    assert Path(eventfolder.POINTER_FILE).read_text(encoding="utf-8") == str(event)


def test_hidden_single_shot_of_a_strip_only_keeps_the_original(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(eventfolder, "base_directory", _real_base_directory)
    cfg = _config(tmp_path / "out")
    eventfolder.save_item(_item(tmp_path, False, True), cfg)
    event = tmp_path / "out" / "MIS XV LUCIA♥ 5-12-26"
    assert (event / "Originales" / "o.jpg").is_file()
    assert not (event / "Con marco").exists()


def test_a_failure_never_raises(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(eventfolder, "base_directory", _real_base_directory)
    blocker = tmp_path / "file"
    blocker.write_text("x")
    eventfolder.save_item(_item(tmp_path, True, True), _config(blocker))  # a file where a folder should be
