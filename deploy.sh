#!/bin/bash
# ============================================================
# Lectus AI — One-Click Deploy Script
# Usage: chmod +x deploy.sh && ./deploy.sh
# ============================================================

set -e
BOLD="\033[1m"
GREEN="\033[0;32m"
CYAN="\033[0;36m"
YELLOW="\033[0;33m"
RED="\033[0;31m"
RESET="\033[0m"

echo -e "${CYAN}${BOLD}"
echo "  ██╗     ███████╗ ██████╗████████╗██╗   ██╗███████╗     █████╗ ██╗"
echo "  ██║     ██╔════╝██╔════╝╚══██╔══╝██║   ██║██╔════╝    ██╔══██╗██║"
echo "  ██║     █████╗  ██║        ██║   ██║   ██║███████╗    ███████║██║"
echo "  ██║     ██╔══╝  ██║        ██║   ██║   ██║╚════██║    ██╔══██║██║"
echo "  ███████╗███████╗╚██████╗   ██║   ╚██████╔╝███████║    ██║  ██║██║"
echo "  ╚══════╝╚══════╝ ╚═════╝   ╚═╝    ╚═════╝ ╚══════╝    ╚═╝  ╚═╝╚═╝"
echo -e "${RESET}"
echo -e "${BOLD}🚀 Lectus AI — Permanent Deployment Setup${RESET}"
echo "============================================================"

# ── Step 1: Check Git ────────────────────────────────────────
echo -e "\n${BOLD}[1/5] Checking Git setup...${RESET}"
if ! git rev-parse --git-dir > /dev/null 2>&1; then
  echo -e "${YELLOW}Initialising git repo...${RESET}"
  git init
  git branch -M main
fi

# ── Step 2: Create .gitignore ────────────────────────────────
echo -e "\n${BOLD}[2/5] Creating .gitignore...${RESET}"
cat > .gitignore << 'EOF'
.env
venv/
__pycache__/
*.pyc
*.pyo
*.db
chroma_data/
.DS_Store
nohup.out
EOF
echo -e "${GREEN}✅ .gitignore created (your .env is safe, never committed)${RESET}"

# ── Step 3: Git add + commit ─────────────────────────────────
echo -e "\n${BOLD}[3/5] Committing code...${RESET}"
git add .
git commit -m "🚀 Lectus AI — initial deployment" 2>/dev/null || echo "Nothing new to commit."

# ── Step 4: Push to GitHub ───────────────────────────────────
echo -e "\n${BOLD}[4/5] Pushing to GitHub...${RESET}"
if git remote | grep -q origin; then
  echo -e "${YELLOW}Remote 'origin' already set. Pushing...${RESET}"
  git push -u origin main
else
  echo -e "${YELLOW}⚠️  No remote found. Please create a GitHub repo and run:${RESET}"
  echo -e "   ${CYAN}git remote add origin https://github.com/YOUR_USERNAME/lectus-ai.git"
  echo -e "   git push -u origin main${RESET}"
  echo ""
  read -p "Paste your GitHub repo URL (or press Enter to skip): " REPO_URL
  if [ -n "$REPO_URL" ]; then
    git remote add origin "$REPO_URL"
    git push -u origin main
    echo -e "${GREEN}✅ Pushed to GitHub!${RESET}"
  fi
fi

# ── Step 5: Render deploy instructions ───────────────────────
echo -e "\n${BOLD}[5/5] Render.com Deployment Instructions${RESET}"
echo "============================================================"
echo -e "${CYAN}Your render.yaml is ready. Do the following:${RESET}"
echo ""
echo "  1. Go to https://render.com → Sign up (free)"
echo "  2. Click 'New +' → 'Web Service'"
echo "  3. Connect your GitHub account → Select 'lectus-ai' repo"
echo "  4. Render auto-detects render.yaml ✅"
echo "  5. Add Environment Variables in Render dashboard:"
echo ""
echo -e "     ${YELLOW}WHATSAPP_TOKEN${RESET}          → your permanent token (see below)"
echo -e "     ${YELLOW}WHATSAPP_PHONE_NUMBER_ID${RESET} → 1015557464974332"
echo -e "     ${YELLOW}WHATSAPP_VERIFY_TOKEN${RESET}   → lectusai_verification"
echo -e "     ${YELLOW}GEMINI_API_KEY${RESET}          → your Gemini key"
echo ""
echo "  6. Click 'Deploy' → Render gives you a permanent URL:"
echo -e "     ${GREEN}https://whatsapp-study-bot.onrender.com${RESET}"
echo ""
echo "  7. Update webhook in Meta Console:"
echo -e "     ${CYAN}https://whatsapp-study-bot.onrender.com/webhook${RESET}"
echo ""
echo "============================================================"
echo -e "${BOLD}⚠️  PERMANENT TOKEN (Important!)${RESET}"
echo "The temporary token expires in 24h. Get a permanent one:"
echo "  → https://business.facebook.com/settings/system-users"
echo "  → Create System User → Generate Token → Never Expires"
echo "============================================================"
echo -e "${GREEN}${BOLD}🎉 Done! Your Lectus AI bot is ready to deploy 24/7!${RESET}"
