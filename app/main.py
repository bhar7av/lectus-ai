"""
Main FastAPI application — WhatsApp Study Bot
Webhook receiver for the Meta WhatsApp Cloud API.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Query, HTTPException, BackgroundTasks
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.database import init_db, get_or_create_user, check_and_increment_question, mark_subscribed, log_document, get_user_stats
from app import whatsapp, rag
from app.models import WhatsAppWebhookPayload

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 StudyBot starting up...")
    init_db()
    logger.info("✅ Database initialized")
    yield
    logger.info("👋 StudyBot shutting down")


app = FastAPI(
    title="WhatsApp Study Bot",
    description="RAG-powered study assistant over WhatsApp",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Webhook Verification (GET) ────────────────────────────────────────────────

@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
):
    """Meta sends a GET request to verify the webhook URL."""
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        logger.info("✅ Webhook verified!")
        return PlainTextResponse(hub_challenge)
    logger.warning("⚠️  Webhook verification failed")
    raise HTTPException(status_code=403, detail="Verification failed")


# ── Webhook Event Handler (POST) ──────────────────────────────────────────────

@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Receives all incoming WhatsApp messages.
    Immediately returns 200 OK, then processes in the background.
    """
    try:
        body = await request.json()
        payload = WhatsAppWebhookPayload(**body)
    except Exception as e:
        logger.error(f"Failed to parse webhook payload: {e}")
        return {"status": "ok"}  # always return 200 to Meta

    for entry in payload.entry:
        for change in entry.changes:
            if change.field != "messages":
                continue
            for message in change.value.messages or []:
                # Get sender name from contacts if available
                name = ""
                for contact in change.value.contacts or []:
                    if contact.wa_id == message.from_:
                        name = contact.profile.name
                        break
                background_tasks.add_task(handle_message, message.from_, name, message)

    return {"status": "ok"}


# ── Message Handler ───────────────────────────────────────────────────────────

async def handle_message(phone: str, name: str, message) -> None:
    """Route incoming messages to the appropriate handler."""
    get_or_create_user(phone, name)
    logger.info(f"📩 {phone} ({name}) | type={message.type}")

    msg_type = message.type

    # ── Document Upload ──────────────────────────────────────────────────────
    if msg_type == "document":
        await handle_document(phone, message.document)

    # ── Text Message ─────────────────────────────────────────────────────────
    elif msg_type == "text":
        text = message.text.body.strip()
        await handle_text(phone, name, text)

    # ── Unsupported type ─────────────────────────────────────────────────────
    else:
        await whatsapp.send_message(
            phone,
            "🤖 I can currently handle *text questions* and *PDF/text file uploads*.\n"
            "Send me your notes as a PDF or ask me a question!",
        )


async def handle_document(phone: str, doc) -> None:
    """Download, ingest PDF, and reply with confirmation."""
    filename = doc.filename or "document.pdf"
    await whatsapp.send_message(phone, f"⏳ Processing *{filename}*... please wait!")

    try:
        file_bytes = await whatsapp.download_media(doc.id)
        chunk_count = rag.ingest_document(phone, file_bytes, filename)
        log_document(phone, filename)

        await whatsapp.send_message(
            phone,
            f"✅ *{filename}* uploaded successfully!\n"
            f"📊 Processed *{chunk_count} sections*.\n\n"
            f"Now ask me anything from your notes! 🎓",
        )
    except ValueError as e:
        await whatsapp.send_message(phone, f"❌ Couldn't read that file: {e}")
    except Exception as e:
        logger.error(f"Document ingestion error for {phone}: {e}")
        await whatsapp.send_message(phone, "❌ Something went wrong processing your file. Please try again.")


async def handle_text(phone: str, name: str, text: str) -> None:
    """Handle text messages — commands or Q&A questions."""
    lower = text.lower().strip()

    # ── Commands ─────────────────────────────────────────────────────────────
    if lower in ("hi", "hello", "hey", "start", "/start"):
        await send_welcome(phone, name)
        return

    if lower in ("help", "/help"):
        await send_help(phone)
        return

    if lower in ("stats", "/stats"):
        stats = get_user_stats(phone)
        note_chunks = rag.get_user_note_count(phone)
        msg = (
            f"📊 *Your Stats*\n\n"
            f"📚 Notes stored: *{note_chunks} sections*\n"
            f"❓ Questions asked: *{stats['question_count']}*\n"
            f"🔓 Account: *{'Pro ✨' if stats['is_subscribed'] else 'Free'}*\n"
            f"🎁 Free questions left: *{stats['remaining']}*"
        )
        await whatsapp.send_message(phone, msg)
        return

    if lower in ("clear", "/clear", "reset", "/reset"):
        rag.delete_user_notes(phone)
        await whatsapp.send_message(phone, "🗑️ All your notes have been cleared! Send new PDFs to start fresh.")
        return

    if lower in ("upgrade", "/upgrade", "subscribe", "pro"):
        await whatsapp.send_payment_prompt(phone)
        return

    if lower == "activated":
        # In production: verify Razorpay webhook instead of this shortcut
        await whatsapp.send_message(
            phone,
            "⚡ Checking your payment...\n\n"
            "💡 _Tip: In production, this is verified automatically via Razorpay webhook._\n"
            "For now, contact support to activate manually.",
        )
        return

    # ── Q&A via RAG ──────────────────────────────────────────────────────────
    allowed, remaining = check_and_increment_question(phone)

    if not allowed:
        await whatsapp.send_payment_prompt(phone)
        return

    # Show typing indicator hint
    await whatsapp.send_message(phone, "🤔 Searching your notes...")

    try:
        answer = rag.answer_question(phone, text)
        # Append usage reminder for free users
        if remaining > 0:
            answer += f"\n\n💡 _{remaining} free questions left. /upgrade for unlimited._"
        elif remaining == 0:
            answer += "\n\n⚠️ _That was your last free question! Reply /upgrade to continue._"

        await whatsapp.send_message(phone, answer)
    except Exception as e:
        logger.error(f"RAG error for {phone}: {e}")
        await whatsapp.send_message(phone, "❌ Couldn't generate an answer. Please try again!")


# ── Greeting Messages ─────────────────────────────────────────────────────────

async def send_welcome(phone: str, name: str) -> None:
    first = name.split()[0] if name else "there"
    msg = (
        f"👋 Hey *{first}*! Welcome to *StudyBot* 🎓\n\n"
        "I'm your AI study assistant. Here's what I can do:\n\n"
        "📄 *Upload Notes* — Send me any PDF/text file\n"
        "❓ *Ask Questions* — Ask anything from your notes\n"
        "📊 *Track Progress* — Reply *stats*\n"
        "🔄 *Clear Notes* — Reply *clear*\n\n"
        f"You get *10 free questions* to start. Let's go! 🚀\n\n"
        "_Send a PDF to begin!_"
    )
    await whatsapp.send_message(phone, msg)


async def send_help(phone: str) -> None:
    msg = (
        "🤖 *StudyBot Commands*\n\n"
        "📄 _Send a PDF_ → Upload notes\n"
        "❓ _Ask a question_ → Get an answer\n"
        "📊 *stats* → See your usage\n"
        "🗑️ *clear* → Delete your notes\n"
        "⚡ *upgrade* → Go Pro (₹49/month)\n"
        "❓ *help* → Show this menu\n\n"
        "—\nBuilt with ❤️ for NIT students"
    )
    await whatsapp.send_message(phone, msg)


# ── Health Check ──────────────────────────────────────────────────────────────

@app.get("/")
async def health():
    return {"status": "StudyBot is live 🎓", "version": "1.0.0"}
