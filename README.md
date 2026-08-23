# 🩺 Meridian — Clinical AI Healthcare Assistant

An enterprise-grade, privacy-first AI healthcare platform combining **Retrieval-Augmented Generation (RAG)**, **clinical symptom triage**, **medical safety guardrails**, and **secure account-scoped session persistence**.

Built with **FastAPI**, **Next.js 14 (App Router)**, **ChromaDB**, **LangChain**, and **Tailwind CSS**.

---

## 🌟 Key Highlights

- **Clinical Triage & Risk Stratification**: Automated symptom extraction, severity scoring (1–10), and risk categorization (*Low, Medium, High, Emergency*) with physician specialty recommendations.
- **Hybrid RAG Retrieval Engine**: Semantic vector embeddings paired with keyword search to ground responses in verified medical literature with source citations.
- **Medical Safety & Prompt Guard**: Real-time prompt injection detection, emergency red-flag triggers, and non-prescriptive cautious phrasing.
- **Secure Authentication & Account History**: JWT auth with `httpOnly` cookies, bcrypt password hashing, rate-limited auth endpoints, single-use password reset links, and user-isolated conversation databases.
- **Real-Time Token Streaming**: Server-Sent Events (SSE) for sub-second, ChatGPT-style token-by-token streaming with typing animations.
- **Symptom Wizard & Report Generation**: Interactive step-by-step diagnostic questionnaire and downloadable clinical summary reports.
- **Multi-Language Support**: Automatic language detection and translation across multiple global languages.

---

## 🏗️ Architecture

```
                                  ┌────────────────────────┐
                                  │      Client Web UI     │
                                  │ Next.js 14 App Router  │
                                  │ (Tailwind + Framer UI) │
                                  └───────────┬────────────┘
                                              │
                                              │ HTTP / SSE Stream
                                              ▼
                                  ┌────────────────────────┐
                                  │    FastAPI Gateway     │
                                  │ Security & Rate Limits │
                                  └───────────┬────────────┘
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    │                         │                         │
                    ▼                         ▼                         ▼
         ┌───────────────────┐     ┌───────────────────┐     ┌───────────────────┐
         │ Clinical Triage   │     │ Hybrid RAG Engine │     │  Safety Guard     │
         │ - Symptom Parser  │     │ - Vector DB       │     │ - Prompt Defense  │
         │ - Risk Assessment │     │ - Keyword Search  │     │ - Red Flag Alerts │
         │ - Doctor Matcher  │     │ - Citation Graph  │     │ - Disclaimers     │
         └──────────┬────────┘     └─────────┬─────────┘     └─────────┬─────────┘
                    │                         │                         │
                    └─────────────────────────┼─────────────────────────┘
                                              │
                                              ▼
                                  ┌────────────────────────┐
                                  │ LLM Synthesis Service  │
                                  │ OpenAI / Gemini / Local│
                                  │ (Offline Smart Fallback│
                                  └───────────┬────────────┘
                                              │
                                              ▼
                                  ┌────────────────────────┐
                                  │ Persistence Layer      │
                                  │ SQLite / PostgreSQL DB │
                                  └────────────────────────┘
```

---

## 📁 Project Structure

```
Ai-Healthcare-Chatbot-master/
├── backend/
│   ├── app/
│   │   ├── api/              # REST & SSE streaming endpoints (/chat, /auth, /admin)
│   │   ├── auth/             # JWT security, password hashing, user service
│   │   ├── core/             # Pydantic settings & dependency injection
│   │   ├── models/           # SQLAlchemy database tables & Pydantic schemas
│   │   ├── nlp/              # Symptom extraction & entity matching
│   │   ├── repositories/     # Database session & message persistence
│   │   ├── safety/           # Medical disclaimer & prompt injection guards
│   │   ├── services/         # LLM, RAG vector DB, email & recommendation services
│   │   └── triage/           # Clinical triage engine & emergency rule validator
│   ├── Dockerfile            # Container configuration for backend deployment
│   └── requirements.txt      # Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── app/              # Next.js 14 routes (/, /auth/login, /auth/register, /auth/reset-password)
│   │   ├── components/       # Reusable UI elements (InputBar, MessageBubble, Modals)
│   │   ├── contexts/         # ThemeContext (Dark/Light mode)
│   │   ├── features/chat/    # ChatWorkspace, ChatHistorySidebar, SymptomWizard
│   │   └── services/         # Frontend API client & authentication service
│   ├── package.json          # Frontend npm dependencies
│   ├── tailwind.config.ts    # Custom medical green/slate styling
│   └── next.config.js        # API proxy rewrites & security headers
│
├── data/                     # Medical knowledge base datasets
├── docs/                     # Documentation (SETUP.md, DEPLOYMENT.md)
├── scripts/                  # Data ingestion & testing scripts
├── tests/                    # Automated Pytest suite (61 tests)
│
├── .env.example              # Environment variables template
├── .gitignore                # Git ignore rules for databases, secrets, and caches
├── .vercelignore             # Frontend build optimization exclusions
├── vercel.json               # Vercel deployment configuration
├── docker-compose.yml        # Multi-service local & production container config
├── package.json              # Repository-level npm scripts
└── pytest.ini                # Pytest discovery configuration
```

---

## 🚀 Quick Start

### 1. Prerequisites

- **Python**: 3.10 or higher
- **Node.js**: 18.x or 20.x
- **npm** or **yarn**

---

### 2. Backend Setup

```bash
# 1. Create and activate a Python virtual environment
python -m venv venv
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

# 2. Install backend dependencies
pip install -r backend/requirements.txt

# 3. Create your local environment file
cp .env.example .env

# 4. (Optional) Configure an LLM key in .env:
# OPENAI_API_KEY=sk-...  (or leave blank to use the built-in clinical fallback engine)

# 5. Start the FastAPI server
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

The backend will be live at:
- **API Server**: `http://127.0.0.1:8000`
- **Interactive OpenAPI Docs**: `http://127.0.0.1:8000/docs`
- **Health Check**: `http://127.0.0.1:8000/ready`

---

### 3. Frontend Setup

In a new terminal window:

```bash
# 1. Navigate to the frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Start the Next.js development server
npm run dev
```

The web application will be accessible at:
- **Web App**: `http://localhost:3000`

---

## 🧪 Testing Suite

The codebase comes with comprehensive automated test coverage for both backend services and frontend components.

### Run All Tests

```bash
# Run backend test suite (61 tests)
pytest tests/

# Run frontend test suite (29 tests)
npm test --prefix frontend -- --watchAll=false
```

### Coverage Scope

| Component | Test File | Description |
| :--- | :--- | :--- |
| **Security & Auth** | `tests/test_security_and_scalability.py` | JWT verification, rate limiting, password reset tokens, profile updates |
| **Clinical RAG & Triage** | `tests/test_backend.py` | Symptom extraction, emergency detection, vector retrieval |
| **LLM Provider & Failover** | `tests/test_llm_provider.py` | Circuit breaker, fallback response engine, LiteLLM integrations |
| **Health Reporting** | `tests/test_health_report.py` | Structured health data extraction & PDF report generation |
| **Frontend Workspace** | `frontend/src/features/chat/components/ChatWorkspace.test.tsx` | Auth hydration, workspace rendering, dark mode, sidebars |

---

## ☁️ Deployment Guide

### Frontend on Vercel
1. Import this repository into [Vercel](https://vercel.com).
2. `vercel.json` is pre-configured to target the `frontend/` directory.
3. In Vercel Project Settings, add the Environment Variable:
   - `BACKEND_URL`: `https://your-backend-api.onrender.com`
4. Click **Deploy**.

### Backend on Render / Railway / Docker
1. Create a new **Web Service** pointing to your repository.
2. Select **Docker** environment using `backend/Dockerfile`.
3. Set the required environment variables:
   - `SECRET_KEY`: A strong 32-byte secret (`openssl rand -hex 32`)
   - `ALLOWED_ORIGINS`: `["https://your-app.vercel.app","http://localhost:3000"]`
   - `FRONTEND_URL`: `https://your-app.vercel.app`
4. Set the Health Check Path to `/ready`.

For detailed step-by-step deployment instructions, see [📖 docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

---

## 🔒 Security & Privacy

- **Data Isolation**: Conversation sessions are strictly scoped to the authenticated user ID and never shared across accounts.
- **httpOnly Cookies**: JWT access tokens are stored in secure, `httpOnly`, `SameSite=Lax` cookies to mitigate XSS risks.
- **Anti-Enumeration**: Authentication endpoints return uniform responses to prevent user account enumeration.
- **Rate Limiting**: Brute-force protection on `/login`, `/forgot-password`, and `/reset-password` (10 requests/minute).

---

## ⚖️ Medical Disclaimer

> **IMPORTANT**: Meridian is an artificial intelligence assistant designed strictly for **informational and educational purposes**. It is **not** a licensed medical device and does **not** provide definitive clinical diagnoses, prescribe medications, or replace professional medical consultations.
>
> If you or someone around you is experiencing severe symptoms (e.g., crushing chest pain, difficulty breathing, sudden weakness, or high fever with stiff neck), please **call 911 / 112 / 999 or go to the nearest emergency medical facility immediately**.

---

## 📄 License

This project is open-source software licensed under the [MIT License](LICENSE).
