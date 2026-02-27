from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List


class WhatsAppProfile(BaseModel):
    name: str


class WhatsAppContact(BaseModel):
    profile: WhatsAppProfile
    wa_id: str


class WhatsAppTextBody(BaseModel):
    body: str


class WhatsAppDocument(BaseModel):
    id: str
    filename: Optional[str] = "document.pdf"
    mime_type: Optional[str] = "application/pdf"
    sha256: Optional[str] = None


class WhatsAppAudio(BaseModel):
    id: str
    mime_type: Optional[str] = None


class WhatsAppMessage(BaseModel):
    # Pydantic V2: use Field(alias=) instead of deprecated Config.fields
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from")  # "from" is a reserved Python keyword
    id: str
    timestamp: str
    type: str  # "text", "document", "audio", etc.
    text: Optional[WhatsAppTextBody] = None
    document: Optional[WhatsAppDocument] = None


class WhatsAppValue(BaseModel):
    messaging_product: str
    metadata: dict
    contacts: Optional[List[WhatsAppContact]] = []
    messages: Optional[List[WhatsAppMessage]] = []


class WhatsAppChange(BaseModel):
    value: WhatsAppValue
    field: str


class WhatsAppEntry(BaseModel):
    id: str
    changes: List[WhatsAppChange]


class WhatsAppWebhookPayload(BaseModel):
    object: str
    entry: List[WhatsAppEntry]

