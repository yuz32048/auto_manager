from fastapi import APIRouter

from app.core.config import get_settings
from app.services.libreoffice_service import detect_libreoffice

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/dependencies")
def system_dependencies() -> dict[str, object]:
    settings = get_settings()
    libreoffice = detect_libreoffice()
    return {
        "libreoffice": {
            "available": libreoffice.available,
            "path": libreoffice.path,
            "version": libreoffice.version,
            "message": libreoffice.message,
        },
        "onlyoffice": {
            "configured": bool(settings.onlyoffice_server_url),
            "url": settings.onlyoffice_server_url,
        },
    }
