from unittest.mock import patch

from fastapi.testclient import TestClient

from photobooth.appconfig import appconfig
from photobooth.container import container
from photobooth.utils import printing

from ...util import dummy_mediaitem


def test_print_item_then_ask_again(client: TestClient):
    appconfig.uisettings.FRONTPAGE_TITLE = "PRUEBA API IMPRESION"
    item = dummy_mediaitem()
    container.mediacollection_service.add_item(item)

    with patch.object(printing, "_send_to_printer") as send, patch.object(printing._executor, "submit", side_effect=lambda fn, *a: fn(*a)):
        first = client.post(f"/print/item/{item.id}?copies=2")
        assert first.status_code == 200 and first.json()["copies"] == 2
        assert send.call_count == 1

        assert client.get(f"/print/item/{item.id}").json()["printed"] == 2

        again = client.post(f"/print/item/{item.id}?copies=1")
        assert again.status_code == 409
        assert again.json()["detail"]["reason"] == "already_printed"

        forced = client.post(f"/print/item/{item.id}?copies=1&force=true")
        assert forced.status_code == 200

    assert client.get("/print/status").json()["sheets_printed"] == 3


def test_print_file_outside_the_events_folder_is_refused(client: TestClient, tmp_path):
    outside = tmp_path / "x.jpg"
    outside.write_bytes(b"x")
    assert client.post("/print/file", json={"path": str(outside)}).status_code == 400
