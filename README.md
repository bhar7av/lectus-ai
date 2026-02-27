# 🎓 WhatsApp Study Bot

> **A RAG-powered AI study assistant on WhatsApp — built for college students, monetized from day one.**

Upload your notes/PDFs to WhatsApp, ask questions, get instant AI answers. Built entirely on free tiers with a ₹49/month paywall.

---

## ✨ Features

- 📄 **PDF/Text Upload** — Send any notes file to WhatsApp
- 🤖 **AI Q&A** — Ask anything from your uploaded notes
- 🧠 **Per-user RAG** — Each user has their own private notes collection
- 🔒 **Freemium Paywall** — 10 free questions, then ₹49/month
- 📊 **Usage Tracking** — SQLite-based usage and subscription management
- 🚀 **Deploy-ready** — One-click deploy to Render.com

---

## 🛠️ Tech Stack

| Layer | Tool |
|---|---|
| **WhatsApp API** | Meta WhatsApp Cloud API (free) |
| **Backend** | FastAPI + Python 3.11 |
| **LLM** | Gemini 1.5 Flash (free tier) |
| **Embeddings** | Gemini text-embedding-004 (free) |
| **Vector DB** | ChromaDB (persistent, local) |
| **Database** | SQLite (usage tracking) |
| **PDF Parsing** | PyMuPDF |
| **Deployment** | Render.com (free tier) |
| **Payments** | Razorpay Payment Links |

---

## 🚀 Setup Guide

### Step 1 — Clone & Install Dependencies

```bash
cd whatsapp-study-bot
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2 — Configure Environment Variables

```bash
cp .env.example .env
# Edit .env with your API keys (see below)
```

### Step 3 — Get Your API Keys (All Free)

#### 🔑 Gemini API Key (Google AI Studio)
1. Go to [aistudio.google.com](https://aistudio.google.com/app/apikey)
2. Click **"Create API Key"**
3. Copy and paste into `.env` as `GEMINI_API_KEY`

#### 📱 Meta WhatsApp Cloud API
1. Go to [developers.facebook.com](https://developers.facebook.com)
2. Create a new app → Select **"Business"** type
3. Add **WhatsApp** product
4. Go to **WhatsApp → API Setup**
5. Copy `Access Token` → `.env` as `WHATSAPP_TOKEN`
6. Copy `Phone Number ID` → `.env` as `WHATSAPP_PHONE_NUMBER_ID`
7. Set any secret string as `WHATSAPP_VERIFY_TOKEN`

#### 💳 Razorpay Payment Link (Optional, for Payments)
1. Sign up at [razorpay.com](https://razorpay.com)
2. Go to **Payment Links → Create**
3. Set amount ₹49, title "StudyBot Pro"
4. Copy link into `.env` as `RAZORPAY_PAYMENT_LINK`

### Step 4 — Run Locally

```bash
uvicorn app.main:app --reload --port 8000
```

### Step 5 — Expose Locally with ngrok (for Webhook Testing)

```bash
# Install ngrok: https://ngrok.com/download
ngrok http 8000
```

Copy the `https://xxxx.ngrok-free.app` URL.

### Step 6 — Set Webhook in Meta Developer Console

1. In Meta Developer Console → WhatsApp → Configuration
2. Set **Callback URL**: `https://xxxx.ngrok-free.app/webhook`
3. Set **Verify Token**: same value as `WHATSAPP_VERIFY_TOKEN` in your `.env`
4. Subscribe to **messages** field
5. Click **Verify and Save**

---

## ☁️ Deploy to Render.com (Free)

1. Push your code to GitHub:
   ```bash
   git init && git add . && git commit -m "initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/whatsapp-study-bot.git
   git push -u origin main
   ```
2. Go to [render.com](https://render.com) → **New Web Service**
3. Connect your GitHub repo
4. Render will auto-detect `render.yaml`
5. Add your env vars in the Render dashboard
6. After deploy, update your Meta webhook URL to the Render URL

---

## 🧪 Run Tests

```bash
pytest tests/ -v
```

---

## 📡 API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Health check |
| `GET` | `/webhook` | WhatsApp webhook verification |
| `POST` | `/webhook` | Receive WhatsApp messages |

---

## 💬 Bot Commands

| Command | Action |
|---|---|
| `hi` / `hello` | Welcome message |
| `help` | Show all commands |
| `stats` | Your usage stats |
| `clear` | Delete all your notes |
| `upgrade` | Get the payment link |

---

## 💰 Revenue Model

- **Free Tier**: 10 questions per user
- **Pro**: ₹49/month — unlimited questions
- **500 students × ₹49 = ₹24,500/month** passively

---

## 🗺️ Roadmap

- [ ] Razorpay webhook for automatic subscription activation
- [ ] Image/photo of handwritten notes (Gemini Vision)
- [ ] Quiz generation from notes
- [ ] Group study mode
- [ ] Multi-language support (Hindi, Telugu, Tamil)

---

Built with ❤️ for NIT students by a fellow student.
