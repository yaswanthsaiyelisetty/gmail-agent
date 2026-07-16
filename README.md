# Gmail Support Agent

AI-powered Gmail support dashboard for local customer-support automation. The application connects to Gmail, syncs customer emails into tickets, analyzes them with Gemini, generates human-reviewed draft replies, supports Gmail thread replies, indexes company knowledge with pgvector, and provides operational analytics.

## Core capabilities

- User signup, login, JWT authentication, and workspace setup.
- Secure Gmail OAuth connection with backend-only token storage.
- Manual Gmail inbox sync into support tickets.
- Ticket inbox and ticket detail pages.
- Gemini-powered email summary, intent detection, sentiment analysis, urgency detection, escalation detection, and draft reply generation.
- Human-in-the-loop draft review, editing, and Gmail reply sending in the original conversation thread.
- Knowledge Base with pasted text and local file upload support.
- Supported local Knowledge Base files: TXT, Markdown, CSV, DOCX, and text-based PDF.
- Gemini embeddings stored in PostgreSQL with pgvector for RAG search.
- Knowledge-grounded draft generation using retrieved company policy/FAQ context.
- Analytics dashboard for email volume, ticket status, intents, sentiment, urgency, escalations, response time, and AI usage.
- Admin settings for workspace name, company name, brand tone, default reply language, and support signature.
- Docker Compose local stack with PostgreSQL/pgvector, Redis, Azurite, FastAPI, worker, and Next.js.

## Tech stack

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- Recharts
- Lucide icons

### Backend

- FastAPI
- Python 3.12
- SQLAlchemy
- Alembic
- Celery worker scaffold

### Data and infrastructure

- PostgreSQL with pgvector
- Redis
- Azurite for local Azure Storage-compatible development
- Docker Compose

### AI and email

- Gemini API for analysis, draft generation, and embeddings
- Gmail API for reading messages and sending thread replies
- Google OAuth 2.0 for Gmail account connection

## Prerequisites

- Node.js 22 or newer
- Python 3.12
- Docker Desktop with Docker Compose
- Google OAuth client credentials with Gmail API enabled
- Gemini API key

## Environment setup

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Update `.env` with your local credentials:

```env
GOOGLE_OAUTH_CLIENT_ID=your-google-client-id
GOOGLE_OAUTH_CLIENT_SECRET=your-google-client-secret
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/gmail/callback
GMAIL_OAUTH_SCOPES=["https://www.googleapis.com/auth/gmail.readonly","https://www.googleapis.com/auth/gmail.send"]

GEMINI_API_KEY=your-gemini-api-key
GEMINI_ANALYSIS_MODEL=gemini-2.5-flash
GEMINI_DRAFT_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSIONS=768

JWT_SECRET_KEY=replace-with-a-long-random-secret
TOKEN_ENCRYPTION_SECRET=replace-with-a-long-random-token-encryption-secret
WEB_APP_URL=http://localhost:3000
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

Keep `.env` private. Do not commit real Google, Gemini, JWT, database, Redis, or token-encryption secrets.

## Google OAuth setup

In Google Cloud Console:

1. Create or select a Google Cloud project.
2. Enable the Gmail API.
3. Configure the OAuth consent screen.
4. Create OAuth 2.0 Client ID credentials for a web application.
5. Add this authorized redirect URI:

   ```text
   http://localhost:8000/api/v1/gmail/callback
   ```

6. If the OAuth app is in testing mode, add your Gmail account as a test user.

The application requests Gmail read-only and send scopes. Gmail access and refresh tokens are handled only by the backend.

## Run locally with Docker

Start the full local stack:

```powershell
docker compose up -d --build
```

Apply database migrations:

```powershell
docker compose exec -T api python -m alembic upgrade head
```

Open the app:

```text
http://localhost:3000
```

API health:

```text
http://localhost:8000/api/v1/health/ready
```

API docs:

```text
http://localhost:8000/docs
```

Useful Docker commands:

```powershell
docker compose ps
docker compose logs -f api
docker compose logs -f web
docker compose logs -f worker
docker compose down
```

## Run locally without containerizing the app

Install frontend dependencies:

```powershell
npm install --prefix apps/web
```

Create and install the Python environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e apps/api
```

Start only infrastructure services:

```powershell
docker compose up -d postgres redis azurite
```

Apply migrations:

```powershell
Set-Location apps/api
..\..\.venv\Scripts\python.exe -m alembic upgrade head
Set-Location ..\..
```

Start the backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps/api --reload --port 8000
```

Start the frontend in another terminal:

```powershell
npm run dev:web
```

## Local test workflow

Use this flow to verify the complete local Gmail support workflow:

1. Open `http://localhost:3000`.
2. Sign up and create a workspace.
3. Open the Gmail connection page and connect the support Gmail account.
4. From another email account, send a test customer email to the connected Gmail account.
5. Open the Ticket inbox and click `Sync Gmail`.
6. Open the new ticket.
7. Click `Run Gemini processing`.
8. Review the AI summary, intent, sentiment, urgency, escalation reason, and draft reply.
9. Edit the draft if needed.
10. Click `Send reply through Gmail`.
11. Confirm the sender receives the reply in the original Gmail thread.

Example test email:

```text
Subject: Refund request for damaged product

Hi support team,

I received my product today, but it arrived damaged. Can I get a refund or replacement?
Please help me as soon as possible.

Thanks,
Customer
```

## Knowledge Base and RAG workflow

The Knowledge Base lets you add business policies and FAQ content so Gemini drafts can use company-specific context.

1. Open the Knowledge Base page.
2. Add a document by pasting text or uploading a local file.
3. Supported local files are TXT, Markdown, CSV, DOCX, and text-based PDF.
4. The backend extracts text, splits it into chunks, generates Gemini embeddings, and stores vectors in PostgreSQL using pgvector.
5. Use the Knowledge Base search box to verify retrieval.
6. Run Gemini processing on relevant tickets to generate drafts using retrieved knowledge context.

Example policy text:

```text
Refund Policy:
Customers can request review for damaged or missing products within 7 days of delivery.
Support agents must not promise refunds automatically.
Refund disputes should be escalated to a manager for human review.
```

## Application pages

- `/` - Landing page
- `/signup` - Create account
- `/login` - Log in
- `/workspace` - Workspace setup
- `/dashboard` - Main dashboard
- `/gmail` - Gmail connection
- `/tickets` - Ticket inbox
- `/tickets/[ticketId]` - Ticket detail, AI processing, draft review, and reply sending
- `/ai` - Gemini processing queue
- `/knowledge` - Knowledge Base text/file upload and search
- `/analytics` - Support analytics dashboard
- `/settings` - Workspace and AI reply settings

## API endpoints

All backend endpoints are prefixed with `/api/v1`.

### Auth

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`

### Workspace

- `POST /workspaces`
- `GET /workspaces/current`
- `PUT /workspaces/current`

### Gmail

- `GET /gmail/connect`
- `GET /gmail/callback`
- `GET /gmail/status`
- `POST /gmail/sync`
- `DELETE /gmail/disconnect`

### Emails

- `GET /emails`
- `GET /emails/{email_id}`

### Tickets

- `GET /tickets`
- `GET /tickets/{ticket_id}`
- `PUT /tickets/{ticket_id}/status`
- `POST /tickets/{ticket_id}/send-reply`

### AI

- `POST /ai/process-ticket/{ticket_id}`
- `POST /ai/regenerate-draft/{ticket_id}`
- `GET /ai/tickets/{ticket_id}/drafts`

### Knowledge Base

- `POST /knowledge/create`
- `POST /knowledge/upload`
- `GET /knowledge`
- `GET /knowledge/{document_id}`
- `DELETE /knowledge/{document_id}`
- `POST /knowledge/search`

### Analytics

- `GET /analytics/overview`
- `GET /analytics/volume`
- `GET /analytics/intents`
- `GET /analytics/sentiment`
- `GET /analytics/status`
- `GET /analytics/urgency`
- `GET /analytics/response-time`
- `GET /analytics/escalations`

### Health

- `GET /health/live`
- `GET /health/ready`

## Validation

Run frontend checks:

```powershell
npm run lint:web
npm run test:web
npm run build:web
```

Run backend checks:

```powershell
Set-Location apps/api
..\..\.venv\Scripts\python.exe -m ruff check --no-cache .
..\..\.venv\Scripts\python.exe -m mypy --config-file pyproject.toml --no-incremental app
..\..\.venv\Scripts\python.exe -m pytest
Set-Location ..\..
```

Run local health checks:

```powershell
Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/v1/health/ready
Invoke-WebRequest -UseBasicParsing http://localhost:3000/api/health
```

## Security notes

- Gmail tokens are never exposed to the frontend.
- Gmail tokens are encrypted before storage.
- Customer emails and uploaded knowledge documents are treated as untrusted input.
- AI-generated replies require human review before sending.
- Gemini must not invent company policy when Knowledge Base context is missing.
- Keep real credentials only in `.env` or your local secret manager.

## Project structure

```text
.
├── apps
│   ├── api
│   │   ├── alembic
│   │   ├── app
│   │   │   ├── api
│   │   │   ├── core
│   │   │   ├── models
│   │   │   ├── repositories
│   │   │   ├── schemas
│   │   │   ├── services
│   │   │   └── workers
│   │   ├── Dockerfile
│   │   ├── pyproject.toml
│   │   └── requirements.lock
│   └── web
│       ├── src
│       │   ├── app
│       │   ├── components
│       │   └── lib
│       ├── Dockerfile
│       └── package.json
├── docker-compose.yml
├── DEVELOPMENT_PLAN.md
└── README.md
```
