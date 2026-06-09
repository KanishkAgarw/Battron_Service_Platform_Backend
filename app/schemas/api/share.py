"""Share helper schemas."""
from __future__ import annotations

from pydantic import BaseModel


class ShareResponse(BaseModel):
    whatsapp_url: str
    text: str
