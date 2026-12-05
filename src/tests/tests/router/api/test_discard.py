import logging
from pathlib import Path

from fastapi.testclient import TestClient

from photobooth.appconfig import appconfig
from photobooth.container import container
from photobooth.utils import eventfolder

from ...util import dummy_mediaitem

logger = logging.getLogger(name=None)


def test_repeat_moves_the_copies_to_descartadas_and_removes_the_item(client: TestClient):
    item = dummy_mediaitem()
    container.mediacollection_service.add_item(item)  # also copies to the event folder

    event = eventfolder.event_directory(appconfig)
    original_copy = event / eventfolder.ORIGINALS / Path(item.captured_original).name
    framed_copy = event / eventfolder.FRAMED / Path(item.processed).name
    assert original_copy.is_file() and framed_copy.is_file()

    response = client.post(f"/discard/{item.id}")

    assert response.status_code == 200
    assert response.json()["discarded"] >= 1
    assert not original_copy.exists() and not framed_copy.exists()
    assert (event / eventfolder.DISCARDED / original_copy.name).is_file()  # nothing is lost
    assert (event / eventfolder.DISCARDED / framed_copy.name).is_file()
    assert client.get(f"/mediacollection/{item.id}").status_code != 200  # gone from the gallery


def test_repeat_unknown_item_is_404(client: TestClient):
    from uuid import uuid4

    assert client.post(f"/discard/{uuid4()}").status_code == 404
