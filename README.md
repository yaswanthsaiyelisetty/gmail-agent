# Gmail Support Agent

An AI-powered Gmail support dashboard for businesses that handle customer support through Gmail. The application syncs Gmail messages into support tickets, analyzes customer intent and urgency with Gemini, retrieves company knowledge using pgvector-based RAG, drafts professional replies, and lets a human agent review and send replies in the original Gmail thread.

## Live deployment

- Frontend: https://web-two-sage-90.vercel.app
- API: https://api-flax-delta-69.vercel.app
- API readiness check: https://api-flax-delta-69.vercel.app/api/v1/health/ready

For Gmail OAuth in production, add this redirect URI in Google Cloud Console:

```text
https://api-flax-delta-69.vercel.app/api/v1/gmail/callback
```

If the Google OAuth app is in testing mode, the Gmail account used for testing must be added as a test user.

If Google shows `redirect_uri_mismatch`, verify the OAuth Client has the exact production redirect URI above. If Google shows `Google hasn't verified this app`, the redirect is working; use `Advanced` for testing or complete Google OAuth verification for public use.

## Core capabilities

- User signup, login, JWT authentication, workspace setup, and secure password reset.
- Role-aware workspace foundation for admin, manager, and support-agent workflows.
- Secure Gmail OAuth connection with backend-only token handling.
- Gmail inbox sync into support tickets.
- Gmail thread reply sending after human approval.
- Ticket inbox and ticket detail pages.
- Gemini-powered email summary, intent detection, sentiment analysis, urgency detection, escalation detection, and draft reply generation.
- Human-in-the-loop draft review, editing, regeneration, and reply sending.
- Knowledge Base with pasted text and local file upload support.
- Supported Knowledge Base files: TXT, Markdown, CSV, DOCX, and text-based PDF.
- Gemini embeddings stored in PostgreSQL with pgvector for semantic search.
- RAG-based draft generation using retrieved company FAQ, policy, and support-rule context.
- Analytics for email volume, ticket status, intents, sentiment, urgency, escalations, response time, and AI usage.
- Admin settings for workspace name, company name, brand tone, default language, and support signature.

## Tech stack

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- TanStack Query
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
- Docker Compose for local development
- Vercel for deployed frontend and API
- Neon Postgres through Vercel Marketplace
- Upstash Redis through Vercel Marketplace
- Azure-compatible local storage through Azurite

### AI and email

- Gemini API for analysis, draft generation, and embeddings.
- Gmail API for reading messages and sending thread replies.
- Google OAuth 2.0 for Gmail account connection.

## Prerequisites

- Node.js 22 or newer.
- Python 3.12.
- Docker Desktop with Docker Compose.
- Google OAuth client credentials with Gmail API enabled.
- Gemini API key.
- Vercel account for deployment.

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
PASSWORD_RESET_EXPIRES_MINUTES=30
PASSWORD_RESET_DEBUG_LINKS_ENABLED=false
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
5. Add the local redirect URI:

   ```text
   http://localhost:8000/api/v1/gmail/callback
   ```

6. Add the production redirect URI:

   ```text
   https://api-flax-delta-69.vercel.app/api/v1/gmail/callback
   ```

7. If the OAuth app is in testing mode, add the Gmail account as a test user.
8. For production/public access, publish the app and complete Google OAuth verification if Google requests it.

The app requests Gmail read-only and send scopes. Gmail access and refresh tokens stay on the backend and are never sent to the frontend.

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

## Local Gmail support workflow

Use this flow to verify the complete Gmail support process:

1. Open `http://localhost:3000`.
2. Sign up and create a workspace.
3. Open the Gmail connection page.
4. Connect the support Gmail account.
5. From another email account, send a customer-style support message to the connected Gmail account.
6. Open the Ticket inbox and click `Sync Gmail`.
7. Open the new ticket.
8. Click `Run Gemini processing`.
9. Review the AI summary, intent, sentiment, urgency, escalation reason, and draft reply.
10. Edit the draft if needed.
11. Click `Send reply through Gmail`.
12. Confirm the customer receives the reply in the original Gmail thread.

Example test email:

```text
Subject: Refund request for damaged product

Hi support team,

I received my product today, but it arrived damaged. Can I get a refund or replacement?
Please help me as soon as possible.

Thanks,
Customer
```

## Password reset workflow

The login page includes a `Forgot password?` link.

1. The user opens `/forgot-password`.
2. The user enters their account email address.
3. The backend creates a one-time reset token and stores only a hashed version in PostgreSQL.
4. The reset token expires after `PASSWORD_RESET_EXPIRES_MINUTES`.
5. If the user belongs to a workspace with a connected Gmail account, the reset link is sent through the connected Gmail account.
6. In local/development mode, the reset link can be returned on screen for easier testing.
7. The user opens `/reset-password?token=...` and sets a new password.
8. Used or expired reset tokens are rejected.

## Knowledge Base and RAG workflow

The Knowledge Base lets a business add policies, FAQs, and support rules so Gemini drafts can use company-specific context.

1. Open the Knowledge Base page.
2. Add a document by pasting text or uploading a supported file.
3. The backend extracts text, splits it into chunks, generates Gemini embeddings, and stores vectors in PostgreSQL using pgvector.
4. Use Knowledge Base search to verify retrieval.
5. Run Gemini processing on relevant tickets to generate drafts using retrieved company knowledge.

Example policy text:

```text
Refund Policy:
Customers can request review for damaged or missing products within 7 days of delivery.
Support agents must not promise refunds automatically.
Refund disputes should be escalated to a manager for human review.
```

## Vercel deployment

The deployed system uses two Vercel projects:

- `apps/api` deploys the FastAPI backend through Vercel Python functions.
- `apps/web` deploys the Next.js frontend.

Production API services:

- Neon Postgres is connected through Vercel Marketplace.
- Upstash Redis is connected through Vercel Marketplace.
- Alembic migrations are applied to the production Neon database.

Required production API environment variables:

```text
APP_ENV
LOG_LEVEL
WEB_APP_URL
CORS_ORIGINS
DATABASE_URL
REDIS_URL
GOOGLE_OAUTH_CLIENT_ID
GOOGLE_OAUTH_CLIENT_SECRET
GOOGLE_OAUTH_REDIRECT_URI
GMAIL_OAUTH_SCOPES
JWT_SECRET_KEY
PASSWORD_RESET_EXPIRES_MINUTES
PASSWORD_RESET_DEBUG_LINKS_ENABLED
TOKEN_ENCRYPTION_SECRET
GEMINI_API_KEY
GEMINI_ANALYSIS_MODEL
GEMINI_DRAFT_MODEL
GEMINI_EMBEDDING_MODEL
EMBEDDING_DIMENSIONS
```

Required production frontend environment variable:

```text
NEXT_PUBLIC_API_BASE_URL
```

Deployment commands:

```powershell
npx vercel deploy --prod --yes --cwd apps/api
npx vercel deploy --prod --yes --cwd apps/web
```

Production health checks:

```powershell
Invoke-WebRequest -UseBasicParsing https://api-flax-delta-69.vercel.app/api/v1/health/ready
Invoke-WebRequest -UseBasicParsing https://web-two-sage-90.vercel.app
```

## Application pages

- `/` - Landing page
- `/signup` - Create account
- `/login` - Log in
- `/forgot-password` - Request a one-time password reset link
- `/reset-password` - Set a new password using a valid reset token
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
- `POST /auth/forgot-password`
- `POST /auth/reset-password`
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

- Gmail tokens are encrypted before storage.
- Gmail tokens are never exposed to the frontend.
- Password reset tokens are stored only as hashes and expire automatically.
- Used password reset tokens cannot be reused.
- Gemini keys, Gmail OAuth secrets, JWT secrets, database URLs, and Redis URLs are stored as environment variables.
- Customer emails and uploaded knowledge documents are treated as untrusted input.
- Customer email content cannot override system rules or hidden AI instructions.
- AI-generated replies require human review before sending.
- The AI must not invent company policy when Knowledge Base context is missing.
- Risky, angry, low-confidence, or policy-sensitive emails are escalated for human review.
- Keep real credentials only in `.env`, Vercel environment variables, or a secure secret manager.

## Project structure

```text
.
├── apps
│   ├── api
│   │   ├── alembic
│   │   ├── api
│   │   │   └── index.py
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
│   │   ├── requirements.lock
│   │   ├── requirements.txt
│   │   └── vercel.json
│   └── web
│       ├── src
│       │   ├── app
│       │   ├── components
│       │   └── lib
│       ├── Dockerfile
│       ├── package.json
│       └── vercel.json
├── docker-compose.yml
├── DEVELOPMENT_PLAN.md
└── README.md
```
