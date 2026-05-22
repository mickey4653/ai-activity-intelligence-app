# AI Activity Intelligence Dashboard

An AI-powered platform that monitors connected account activity, analyzes productivity patterns, detects anomalies, and generates intelligent summaries across multiple platforms.

## Features

- **Multi-platform integration** — Connect GitHub, Discord, and Google accounts via OAuth
- **Activity ingestion** — Automatically sync commits, PRs, issues, reviews, calendar events, and server memberships
- **AI-powered insights** — Daily/weekly summaries, anomaly detection, and conversational AI chat about your activity (GPT-4o-mini)
- **Desktop-style UI** — Draggable/resizable windows, taskbar, start menu, context menu
- **Real-time dashboard** — System health, connected accounts with brand logos, activity statistics with 7-day charts
- **Toast notifications** — Global error handling with user-friendly feedback
- **Secure token storage** — OAuth tokens encrypted at rest with Fernet

## Architecture

- **Frontend**: React 18 + TypeScript + Vite (desktop-style windowed UI)
- **Backend**: FastAPI + SQLAlchemy (fully async)
- **Database**: PostgreSQL 16
- **AI**: OpenAI API (GPT-4o-mini)
- **Infrastructure**: Docker Compose

## Supported Integrations

| Provider | Data Collected | Setup |
|----------|---------------|-------|
| GitHub | Commits, PRs, issues, reviews, stars, forks, releases | [GitHub OAuth App](https://github.com/settings/developers) |
| Discord | Server memberships, guild info | [Discord Developer Portal](https://discord.com/developers/applications) |
| Google | Calendar events, meetings, attendees | [Google Cloud Console](https://console.cloud.google.com/apis/credentials) |
| Twitch | *(Coming soon)* | — |

---

## Quick Start

### Prerequisites

- **Docker & Docker Compose** (recommended for full stack)
- **OR** for local development:
  - Python 3.12+
  - Node.js 20+
  - PostgreSQL 16 running locally

---

### Option A: Docker Compose (Easiest)

```bash
# 1. Copy and configure environment
cp .env.example .env
# Edit .env with your credentials (see Configuration section below)

# 2. Start everything
docker compose up --build

# 3. Run database migrations
docker compose exec backend alembic upgrade head
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs (Swagger): http://localhost:8000/docs

---

### Option B: Local Development

#### 1. Start PostgreSQL

```bash
docker run -d --name ai-dash-db \
  -e POSTGRES_USER=aidashboard \
  -e POSTGRES_PASSWORD=changeme_in_production \
  -e POSTGRES_DB=activity_intelligence \
  -p 5432:5432 \
  postgres:16-alpine
```

#### 2. Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt

# Run database migrations
alembic revision --autogenerate -m "initial schema"
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --port 8000
```

#### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:5173.

---

## Configuration

Copy `.env.example` to `.env` and fill in:

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `SECRET_KEY` | Yes | Random string for JWT signing (`openssl rand -hex 32`) |
| `ENCRYPTION_KEY` | Yes | Fernet key for token encryption (see below) |
| `GITHUB_CLIENT_ID` | For GitHub | From GitHub OAuth App settings |
| `GITHUB_CLIENT_SECRET` | For GitHub | From GitHub OAuth App settings |
| `DISCORD_CLIENT_ID` | For Discord | From Discord Developer Portal |
| `DISCORD_CLIENT_SECRET` | For Discord | From Discord Developer Portal |
| `GOOGLE_CLIENT_ID` | For Google | From Google Cloud Console |
| `GOOGLE_CLIENT_SECRET` | For Google | From Google Cloud Console |
| `OPENAI_API_KEY` | For AI | From OpenAI platform |

### Generate an Encryption Key

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### OAuth Setup

**GitHub:**
1. https://github.com/settings/developers → New OAuth App
2. Homepage URL: `http://localhost:5173`
3. Callback URL: `http://localhost:8000/api/auth/github/callback`

**Discord:**
1. https://discord.com/developers/applications → New Application
2. OAuth2 → Add redirect: `http://localhost:8000/api/auth/discord/callback`
3. Scopes needed: `identify`, `email`, `guilds`

**Google:**
1. https://console.cloud.google.com/apis/credentials → Create OAuth Client ID (Web)
2. Authorized redirect URI: `http://localhost:8000/api/auth/google/callback`
3. Enable the **Google Calendar API** in your project
4. Add your email as a test user in the OAuth consent screen

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check (no auth) |
| GET | `/api/auth/github/authorize` | Get GitHub OAuth URL |
| GET | `/api/auth/discord/authorize` | Get Discord OAuth URL |
| GET | `/api/auth/google/authorize` | Get Google OAuth URL |
| GET | `/api/auth/me` | Current user profile |
| GET | `/api/accounts/` | List connected accounts |
| DELETE | `/api/accounts/{id}` | Disconnect an account |
| POST | `/api/activities/sync/github` | Sync GitHub activity |
| POST | `/api/activities/sync/discord` | Sync Discord activity |
| POST | `/api/activities/sync/google` | Sync Google Calendar activity |
| POST | `/api/activities/sync/all` | Sync all connected accounts |
| GET | `/api/activities/` | List activities (filterable by provider/type) |
| POST | `/api/insights/summary/daily` | Generate daily AI summary |
| POST | `/api/insights/summary/weekly` | Generate weekly AI summary |
| POST | `/api/insights/anomalies` | Run anomaly detection |
| POST | `/api/insights/chat` | Chat with AI about activity |
| GET | `/api/insights/` | List past insights |

Full interactive docs at: http://localhost:8000/docs

---

## Project Status

- [x] Phase 1: Foundation (Docker, DB schema, API skeleton, React shell)
- [x] Phase 2: GitHub OAuth authentication
- [x] Phase 3: Activity ingestion from GitHub
- [x] Phase 4: Desktop UI polish (start menu, context menu, stats, animations)
- [x] Phase 5: AI layer (summaries, anomaly detection, chat)
- [x] Phase 6: Error handling, loading states, toast notifications
- [x] Phase 7: Discord and Google integrations
- [ ] Phase 8: Twitch integration
- [ ] Phase 9: n8n automation workflows

---

## Troubleshooting

**Backend won't start?**
- Check PostgreSQL is running and accessible
- Verify `DATABASE_URL` in your `.env`
- Run `alembic upgrade head`

**"GitHub/Discord/Google OAuth not configured"?**
- Set the corresponding client ID and secret in `.env`
- Restart the backend

**Google says "Access blocked"?**
- Add your email as a test user in the Google Cloud Console OAuth consent screen

**AI features return 503?**
- Set `OPENAI_API_KEY` in `.env`

**Frontend shows "Cannot reach backend"?**
- Make sure backend is running on port 8000
- Check browser console for CORS errors

**Discord guild memberships showing as anomalies?**
- Fixed in latest version — static snapshot events are excluded from anomaly detection
