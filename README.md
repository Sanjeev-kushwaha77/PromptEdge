# PromptEdge — Enterprise AI Security Gateway

A privacy-preserving centralized AI security gateway that inspects managed
AI requests and responses, applies configurable security policies, and emits
privacy-conscious audit events for enterprise monitoring.

**Academic context:** TY BSc CS Sem VI Mini Project II (2026–27)
**Paper title:** Design and Development of a Privacy-Preserving Centralized
AI Security Gateway for Enterprise Networks

## Team

| Member | Role |
|---|---|
| Prashant Kumar Das | Backend / security engine |
| Sanjeev Kushwaha | Backend / testing / dashboard |

## Problem

Employees can accidentally send passwords, API keys, and confidential business
data to external AI services. Security teams lack centralized visibility and
control over AI requests/responses.

## Scope (First Prototype)

**Included:**
- Explicit FastAPI gateway endpoint (`POST /api/chat`)
- Client authentication (gateway-issued API keys / JWT)
- Prompt inspection: secrets, PII, prompt-injection indicators
- Policy engine: `allow` / `block` / `redact` / `alert`
- Mock/local model adapter first, one real provider adapter if time permits
- Response inspection for selected leakage patterns
- Metadata-only audit logs (no raw prompts by default)

**Not promised:**
- Transparent interception of all browser/AI traffic
- Perfect prompt-injection or hallucination detection
- Multimodal (image/audio/video) inspection
- Production HA / enterprise identity integration

## Tech Stack

| Layer | Technology |
|---|---|
| API gateway | FastAPI + Uvicorn |
| Validation | Pydantic + pydantic-settings |
| Auth | python-jose (JWT) + passlib (bcrypt) |
| Database | PostgreSQL + SQLAlchemy + Alembic |
| PII detection | Microsoft Presidio + spaCy |
| Secret detection | Python `regex` custom patterns |
| HTTP client | httpx |
| Testing | pytest + pytest-asyncio + httpx TestClient |
| Frontend (later) | React + Vite |
| Deployment (later) | Docker + Docker Compose |
| SOC (optional) | Wazuh |

## Setup

```powershell
# 1. Clone the repo
git clone <repo-url>
cd PromptEdge

# 2. Create and activate virtual environment
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment template
cd ..
copy .env.example .env
# Edit .env with real values

# 5. Run the gateway (once main.py is implemented)
cd backend
uvicorn app.main:app --reload