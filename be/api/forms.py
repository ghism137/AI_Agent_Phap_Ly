"""Read/download only allowlisted Phase 8 templates. No model is loaded for raw DOCX."""
from __future__ import annotations

import os
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from forms import catalog
from forms.documents import detail

router = APIRouter(prefix="/api/forms", tags=["forms"])


def _available() -> None:
    if not catalog.enabled() or os.getenv("FORMS_ENABLED", "0") != "1":
        raise HTTPException(404, "Chức năng xem mẫu chưa bật.")


@router.get("/{form_id}")
def get_form(form_id: str) -> dict:
    _available()
    try:
        index = None
        if form_id.startswith("text-"):
            from api.main import get_pipeline
            runner = get_pipeline()
            index = getattr(getattr(runner, "pipeline", runner), "forms", None)
        return detail(form_id, index)
    except KeyError:
        raise HTTPException(404, "Không tìm thấy mẫu này.") from None
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(409, str(exc)) from None


@router.get("/{form_id}/download")
def download_form(form_id: str) -> Response:
    _available()
    try:
        path, data = catalog.source_bytes(catalog.get_record(form_id))
    except KeyError:
        raise HTTPException(404, "Không có DOCX gốc đã đối chiếu cho mẫu này.") from None
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(409, str(exc)) from None
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(path.name)}",
                             "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
