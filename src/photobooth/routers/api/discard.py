import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from ...appconfig import appconfig
from ...container import container
from ...utils import eventfolder

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/discard", tags=["discard"])


@router.post("/{mediaitem_id}")
def api_discard(mediaitem_id: UUID):
    """"Repetir": drop the picture (and the single shots it was made of, for a strip) from the gallery and move its
    copies in the event folder to 'Descartadas'. The frontend then starts the same action again."""
    service = container.mediacollection_service
    try:
        item = service.get_item(mediaitem_id, False)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{mediaitem_id=} cannot be found. {exc}") from exc

    # every item of the same job: the finished strip plus the single shots it is made of
    job_items = [i for i in service.list_items(0, 500) if i.job_identifier == item.job_identifier]
    if item.id not in [i.id for i in job_items]:
        job_items.append(item)

    # first keep the copies safe, then remove from the gallery
    eventfolder.discard_items(job_items, appconfig)
    for job_item in job_items:
        try:
            service.delete_item(job_item)
        except Exception:
            logger.exception(f"could not remove {job_item.id} from the gallery")

    return {"ok": True, "discarded": len(job_items)}
