# Deployment & GitHub Publishing Guide

This guide provides end-to-end instructions for uploading your **AI Healthcare Assistant** to GitHub and deploying both the **Next.js frontend** (via Vercel) and **FastAPI backend** (via Render, Railway, or Docker).

---

## 📁 Repository Structure Overview

```
Ai-Healthcare-Chatbot-master/
├── backend/                  # FastAPI backend server, RAG & clinical triage engine
│   ├── app/
│   │   ├── api/              # REST & SSE streaming endpoints (/chat, /auth, /admin)
│   │   ├── auth/             # JWT security, password hashing, user service
│   │   ├── core/             # Pydantic settings & dependency injection
│   │   ├── models/           # SQLAlchemy database tables & Pydantic schemas
│   │   ├── nlp/              # Symptom extraction NLP models
│   │   ├── repositories/     # Database session & message persistence
│   │   ├── safety/           # Medical disclaimer & prompt injection guards
│   │   ├── services/         # LLM, RAG vector DB, email & doctor recommendations
│   │   └── triage/           # Clinical triage engine & emergency rule validator
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/                 # Next.js 14 (App Router) + Tailwind CSS + Framer Motion
│   ├── src/
│   │   ├── app/              # Routes (/, /auth/login, /auth/register, /auth/reset-password, /admin)
│   │   ├── components/       # UI components (InputBar, MessageBubble, LanguageSelector)
│   │   ├── contexts/         # ThemeContext (Dark/Light mode)
│   │   ├── features/chat/    # ChatWorkspace, ChatHistorySidebar, SymptomWizard
│   │   └── services/         # API client & auth session services
│   ├── package.json
│   ├── tailwind.config.ts
│   └── next.config.js
│
├── data/                     # Medical knowledge base datasets
├── docs/                     # Documentation & setup guides
├── scripts/                  # Data ingestion & automated test scripts
├── tests/                    # Automated Pytest suite (61 tests)
│
├── .gitignore                # Comprehensive ignore rules (secrets, dbs, caches)
├── .vercelignore             # Frontend build optimization rules
├── vercel.json               # Root Vercel deployment configuration
├── render.yaml               # Render.com Blueprint configuration
├── docker-compose.yml        # Multi-container local/production Docker compose
├── package.json              # Root workspace scripts
└── requirements.txt          # Python root dependencies
```

---

## 🚀 Step 1: Uploading to GitHub

### 1. Initialize Git & Check Status
Open your terminal in the project directory:

```bash
# Navigate to the project root
cd "Ai-Healthcare-Chatbot-master"

# Initialize a new Git repository (if not already initialized)
git init
```

### 2. Verify `.gitignore` is Active
Make sure untracked database files and secrets are ignored:
```bash
git status
```
*(You should see `backend/`, `frontend/`, `docs/`, `package.json`, etc., while `.env`, `chatbot.db`, and `node_modules` remain untracked).*

### 3. Stage & Commit Files
```bash
git add .
git commit -m "feat: complete enterprise AI healthcare assistant with FastAPI, Next.js 14, RAG, and secure auth"
```

### 4. Link to your GitHub Repository & Push
Create a new repository on [GitHub](https://github.com/new) (e.g. `ai-healthcare-assistant`), then run:

```bash
git branch -M main
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/<YOUR_REPO_NAME>.git
git push -u origin main
```

---

## ⚡ Step 2: Deploy Frontend on Vercel

The frontend is built with **Next.js 14** and is fully optimized for Vercel.

### 1. Connect to Vercel
1. Go to [vercel.com/new](https://vercel.com/new) and log in with your GitHub account.
2. Select your imported `ai-healthcare-assistant` repository.

### 2. Configure Build & Environment
- **Framework Preset**: `Next.js`
- **Root Directory**: `frontend` *(or leave as `./` — `vercel.json` at root handles the frontend build)*
- **Build Command**: `npm run build`
- **Output Directory**: `.next`

### 3. Set Environment Variables
In the Vercel **Environment Variables** section, add:

| Variable Name | Value | Purpose |
| :--- | :--- | :--- |
| `BACKEND_URL` | `https://your-backend-api.onrender.com` | URL of your deployed FastAPI backend |
| `NEXT_PUBLIC_APP_URL` | `https://your-vercel-domain.vercel.app` | Public frontend URL |

### 4. Click Deploy
Vercel will build the static assets, optimize routes, and deploy the application with global edge caching.

---

## 🩺 Step 3: Deploy Backend (FastAPI + ChromaDB)

The backend can be deployed to **Render**, **Railway**, **Fly.io**, or any standard Docker host.

### Deploying on Render.com (Recommended)
1. Go to [render.com](https://render.com) and create a **New Web Service**.
2. Connect your GitHub repository.
3. Configure the service:
   - **Environment**: `Docker`
   - **Dockerfile Path**: `backend/Dockerfile`
   - **Docker Context**: `.`
4. Add the following **Environment Variables** on Render:

| Variable Name | Example Value | Description |
| :--- | :--- | :--- |
| `SECRET_KEY` | `$(openssl rand -hex 32)` | **Required**: Strong secret for JWT tokens |
| `ALLOWED_ORIGINS` | `["https://your-app.vercel.app","http://localhost:3000"]` | CORS allowed origins |
| `FRONTEND_URL` | `https://your-app.vercel.app` | Frontend origin for password reset links |
| `OPENAI_API_KEY` | `sk-...` *(optional)* | OpenAI API key (or leave empty for fallback engine) |
| `DATABASE_URL` | `sqlite:///./chatbot.db` or PostgreSQL URI | Database connection string |
| `DEBUG` | `false` | Disable debug mode in production |

5. Set **Health Check Path** to `/ready`.
6. Click **Create Web Service**.

---

## 🔄 Verification After Deployment

1. **Backend Health Check**:
   Visit `https://<YOUR_BACKEND_URL>/ready` — you should receive:
   ```json
   {
     "status": "ready",
     "checks": {
       "vector_db": "healthy",
       "llm_provider": "configured"
     }
   }
   ```

2. **Frontend Chat & Auth Verification**:
   - Open your Vercel URL `https://<YOUR_APP>.vercel.app/`.
   - You will be redirected to `/auth/login` (mandatory auth).
   - Register an account, log in, and test symptom checks and conversation history saving.
