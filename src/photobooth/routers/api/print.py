import logging
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from ...appconfig import appconfig
from ...container import container
from ...utils import eventfolder, printing

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/print", tags=["print"])


class PrintFileRequest(BaseModel):
    path: str
    copies: int = 1
    force: bool = False


@router.get("/status")
def api_print_status():
    """Printer, sheets used in this event and sheets left (if a limit is set)."""
    return printing.status(appconfig)


@router.get("/item/{mediaitem_id}")
def api_print_item_info(mediaitem_id: UUID):
    try:
        item = container.mediacollection_service.get_item(mediaitem_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"printed": printing.copies_printed(appconfig, Path(item.processed).name)}


@router.post("/item/{mediaitem_id}")
def api_print_item(mediaitem_id: UUID, copies: int = 1, force: bool = False):
    """"Guardar e imprimir": prints the finished picture. 409 with a reason when it needs the operator's confirmation."""
    try:
        item = container.mediacollection_service.get_item(mediaitem_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    try:
        return printing.request_print(appconfig, Path(item.processed), copies, force)
    except printing.PrintRefused as refusal:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"reason": refusal.reason, "message": str(refusal)}) from refusal


@router.post("/file")
def api_print_file(request: PrintFileRequest):
    """Reprint a picture from the event folder (used by the event panel). Only files inside the events folder."""
    target = Path(request.path).resolve()
    base = eventfolder.base_directory(appconfig).resolve()
    if base not in target.parents or not target.is_file() or target.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="only pictures inside the events folder can be printed")
    try:
        return printing.request_print(appconfig, target, request.copies, request.force)
    except printing.PrintRefused as refusal:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"reason": refusal.reason, "message": str(refusal)}) from refusal
