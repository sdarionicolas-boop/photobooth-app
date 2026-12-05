"""Example 2nd-level subpackage."""

from fastapi import APIRouter

from . import acquisition, actions, background, config, debug, discard, filter, mediacollection, print, processing, share, signature, sse, system

__all__ = [
    "actions",
    "background",
    "acquisition",  # refers to the 'acquisition.py' file
    "config",  # refers to the 'config.py' file
    "debug",
    "mediacollection",
    "print",
    "processing",
    "filter",
    "share",
    "discard",
    "signature",
    "sse",
    "system",
]

router = APIRouter(prefix="/api")
router.include_router(actions.router)
router.include_router(background.router)
router.include_router(acquisition.router)
router.include_router(config.router)
router.include_router(debug.router)
router.include_router(mediacollection.router)
router.include_router(print.router)
router.include_router(processing.router)
router.include_router(filter.router)
router.include_router(share.router)
router.include_router(discard.router)
router.include_router(signature.router)
router.include_router(sse.router)
router.include_router(system.router)
