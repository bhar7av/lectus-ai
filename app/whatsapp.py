"""
WhatsApp Cloud API client.
Handles sending messages and downloading media.
"""

import httpx
from app.config import get_settings

settings = get_settings()

BASE_URL = "https://graph.facebook.com/v19.0"


async def send_message(to: str, text: str) -> dict:
    """Send a plain-text WhatsApp message."""
    url = f"{BASE_URL}/{settings.whatsapp_phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": text},
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        return resp.json()


async def send_payment_prompt(to: str) -> dict:
    """Send the upgrade message with a Razorpay link."""
    message = (
        "🎓 You've used all *10 free questions*!\n\n"
        "Upgrade to *StudyBot Pro* for unlimited Q&A on all your notes:\n"
        f"👉 *₹49/month* → {settings.razorpay_payment_link}\n\n"
        "After payment, reply *ACTIVATED* and I'll unlock your account instantly! ⚡"
    )
    return await send_message(to, message)


async def download_media(media_id: str) -> bytes:
    """Download a media file (PDF, image, etc.) by its Media ID."""
    headers = {"Authorization": f"Bearer {settings.whatsapp_token}"}

    # Step 1: get the download URL
    async with httpx.AsyncClient(timeout=15) as client:
        meta_resp = await client.get(
            f"{BASE_URL}/{media_id}", headers=headers
        )
        meta_resp.raise_for_status()
        download_url = meta_resp.json()["url"]

        # Step 2: download the actual bytes
        file_resp = await client.get(download_url, headers=headers)
        file_resp.raise_for_status()
        return file_resp.content
