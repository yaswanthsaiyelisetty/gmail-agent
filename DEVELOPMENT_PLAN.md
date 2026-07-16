# AI-Powered Gmail Support Agent

Production development plan and technical architecture  
Version 1.0 — 22 June 2026

## 1. Executive summary

This project is a multi-tenant support operations platform that turns Gmail messages into auditable support tickets. It synchronizes Gmail, analyzes each inbound customer message with the Gemini API, retrieves workspace-specific policy and FAQ content from PostgreSQL/pgvector, prepares a grounded draft, and requires a human agent to approve the reply before Gmail sends it in the original thread.

The production architecture is a TypeScript/Next.js dashboard and a Python/FastAPI API, supported by Celery workers, Azure Managed Redis, Azure Database for PostgreSQL Flexible Server with pgvector, Azure Blob Storage, Azure Key Vault, and Azure Monitor/Application Insights. All application and data-plane services are hosted on Azure Container Apps unless a student subscription limitation requires the documented fallback.

### Product principles

1. **Gmail only.** No Outlook, Microsoft Graph, IMAP, or generic email abstraction is in scope.
2. **Gemini only for generative AI.** Classification, summarization, embeddings, translation, and reply generation use Gemini API models configured through environment settings.
3. **Human approval before send.** Version 1 never auto-sends an AI-generated customer reply.
4. **Grounded or escalated.** Missing or weak knowledge causes human review; it never causes invented policy.
5. **Tenant isolation everywhere.** Every workspace-owned query, queue job, object path, cache key, and vector search is scoped to a workspace.
6. **Asynchronous by default.** Gmail sync, document ingestion, AI processing, and analytics aggregation do not block API requests.
7. **Auditable decisions.** AI runs, draft versions, source citations, status transitions, assignments, edits, and sends are recorded.
8. **Least privilege and secret minimization.** The application requests only Gmail read and send scopes, stores no tokens in the browser, and uses managed identity for Azure resources.

## 2. Scope and release boundaries

### Version 1 must deliver

- Email/password registration, login, refresh, logout, and password reset.
- One or more users per workspace with admin, manager, and agent roles.
- One Gmail connection per workspace initially; the schema supports multiple later.
- Initial Gmail synchronization and reliable incremental polling.
- Ticket creation, classification, prioritization, assignment, notes, escalation, and status history.
- Gemini summaries, intent/sentiment/urgency classification, escalation detection, and grounded draft generation.
- Knowledge uploads for PDF, DOCX, TXT, CSV, and Markdown; extraction, chunking, embedding, indexing, and citations.
- Human draft review, editing, regeneration, and sending in the original Gmail thread.
- Operational dashboard, core analytics, audit trail, observability, backups, and production deployment.

### Explicit non-goals for version 1

- Outlook, Microsoft Graph, IMAP, POP3, shared inbox providers, or omnichannel chat.
- Autonomous or rules-based sending of replies.
- Training or fine-tuning Gemini models.
- Billing, subscriptions, usage invoicing, or a public marketplace.
- CRM, order-management, or payment-provider integrations.
- Gmail push notifications through Google Cloud Pub/Sub. Version 1 uses scheduled incremental polling so Azure remains the application infrastructure. Pub/Sub can be evaluated later if near-real-time delivery becomes essential.
- Storing full binary email attachments. Version 1 stores attachment metadata and fetches a binary only for an explicit, authorized feature.

## 3. Architecture decisions

| Area | Decision | Reason |
|---|---|---|
| Repository | Monorepo with `apps/web`, `apps/api`, and shared infrastructure/docs | Atomic contracts, migrations, and deployments |
| Frontend | Current stable Next.js App Router, React, TypeScript, Tailwind, shadcn/ui, TanStack Query, Recharts | Strong dashboard ecosystem and typed UI |
| API | FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic | Typed REST API and mature Python AI/data tooling |
| Async work | Celery worker plus a single scheduler; Redis broker/result metadata | Durable retries and separation from web requests |
| Hosting | Azure Container Apps for web, API, worker, and scheduler | Container-native scaling and one hosting model |
| Database | Azure PostgreSQL Flexible Server with `vector` extension | Relational system of record plus tenant-filtered vector search |
| Object storage | Private Azure Blob containers | Durable uploads and extracted artifacts |
| Redis | Azure Managed Redis preferred | Current Azure Redis service; use Azure Cache for Redis only as a subscription fallback |
| AI SDK | Google Gen AI Python SDK (`google-genai`) | Current unified Gemini SDK and structured output support |
| AI analysis | One schema-constrained analysis call | Consistent validation and lower cost than many tiny calls |
| AI drafting | Separate call after retrieval and policy gating | Keeps grounding and review decisions explicit |
| Embeddings | Gemini embedding model; name and dimensions are configuration | Model lifecycle can change without rewriting services |
| Gmail sync | Full initial sync, then `history.list` using stored `historyId`; scheduled polling | Efficient, recoverable, no non-Azure event infrastructure |
| Auth | Short-lived JWT access token plus rotating opaque refresh session in secure cookies | Revocable browser sessions without long-lived bearer tokens |
| API style | `/api/v1`, JSON, cursor pagination, idempotency keys on side effects | Evolvable and retry-safe |
| Infrastructure | Bicep and GitHub Actions using Azure workload identity federation | Repeatable environments without stored cloud credentials |

Do not hardcode model names into business logic. Define `GEMINI_ANALYSIS_MODEL`, `GEMINI_DRAFT_MODEL`, `GEMINI_TRANSLATION_MODEL`, `GEMINI_EMBEDDING_MODEL`, and `EMBEDDING_DIMENSIONS` in configuration. Pin SDK versions in lock files; validate configured models during deployment smoke tests.

## 4. System context and runtime architecture

```mermaid
flowchart LR
    U["Admin / Manager / Agent"] --> W["Next.js web app"]
    W --> A["FastAPI REST API"]
    A --> P[("Azure PostgreSQL + pgvector")]
    A --> B["Azure Blob Storage"]
    A --> R["Azure Managed Redis"]
    A --> K["Azure Key Vault"]
    A --> G["Gmail API"]
    A --> Q["Celery queues"]
    Q --> C["Celery workers"]
    S["Celery scheduler"] --> Q
    C --> P
    C --> B
    C --> G
    C --> M["Gemini API"]
    W --> O["Application Insights"]
    A --> O
    C --> O
```

### Deployable processes

- **web:** Next.js application. Serves public pages and the authenticated dashboard.
- **api:** FastAPI REST API. Handles auth, OAuth callbacks, reads/writes, uploads, and job dispatch.
- **worker-default:** ticket lifecycle, notifications, and analytics jobs.
- **worker-ai:** Gemini analysis, embeddings, retrieval, and draft generation. Separate concurrency and rate limits protect API quotas.
- **worker-gmail:** sync and send jobs. Low concurrency per Gmail connection preserves ordering and avoids quota spikes.
- **scheduler:** a single Celery beat instance that enqueues incremental Gmail sync and aggregation work. It must never scale above one replica.

Recommended queue names are `gmail.sync`, `gmail.send`, `ai.analysis`, `ai.draft`, `knowledge.ingest`, `analytics.aggregate`, and `maintenance`. Each job carries `workspace_id`, an entity ID, a correlation ID, and an idempotency key—not raw OAuth tokens or entire email bodies.

## 5. Monorepo folder structure

```text
email-agent/
├── apps/
│   ├── web/
│   │   ├── src/
│   │   │   ├── app/
│   │   │   │   ├── (public)/
│   │   │   │   │   ├── page.tsx
│   │   │   │   │   ├── login/page.tsx
│   │   │   │   │   └── signup/page.tsx
│   │   │   │   ├── (app)/
│   │   │   │   │   ├── layout.tsx
│   │   │   │   │   ├── dashboard/page.tsx
│   │   │   │   │   ├── tickets/page.tsx
│   │   │   │   │   ├── tickets/[ticketId]/page.tsx
│   │   │   │   │   ├── knowledge/page.tsx
│   │   │   │   │   ├── knowledge/upload/page.tsx
│   │   │   │   │   ├── analytics/page.tsx
│   │   │   │   │   ├── team/page.tsx
│   │   │   │   │   ├── settings/page.tsx
│   │   │   │   │   ├── gmail/page.tsx
│   │   │   │   │   └── audit-logs/page.tsx
│   │   │   │   └── auth/callback/page.tsx
│   │   │   ├── components/
│   │   │   │   ├── ui/
│   │   │   │   ├── tickets/
│   │   │   │   ├── drafts/
│   │   │   │   ├── knowledge/
│   │   │   │   └── analytics/
│   │   │   ├── hooks/
│   │   │   ├── lib/
│   │   │   │   ├── api-client.ts
│   │   │   │   ├── auth.ts
│   │   │   │   ├── query-client.ts
│   │   │   │   └── validation.ts
│   │   │   ├── providers/
│   │   │   ├── types/
│   │   │   └── proxy.ts               # Request boundary for the pinned stable Next.js version
│   │   ├── tests/
│   │   ├── public/
│   │   ├── next.config.ts
│   │   └── package.json
│   └── api/
│       ├── app/
│       │   ├── main.py
│       │   ├── api/
│       │   │   ├── dependencies.py
│       │   │   └── v1/
│       │   │       ├── router.py
│       │   │       └── endpoints/
│       │   ├── core/
│       │   │   ├── config.py
│       │   │   ├── security.py
│       │   │   ├── encryption.py
│       │   │   ├── logging.py
│       │   │   ├── telemetry.py
│       │   │   └── exceptions.py
│       │   ├── db/
│       │   │   ├── base.py
│       │   │   ├── session.py
│       │   │   └── models/
│       │   ├── schemas/
│       │   ├── repositories/
│       │   ├── services/
│       │   │   ├── auth/
│       │   │   ├── gmail/
│       │   │   ├── tickets/
│       │   │   ├── gemini/
│       │   │   ├── knowledge/
│       │   │   ├── rag/
│       │   │   ├── replies/
│       │   │   ├── analytics/
│       │   │   ├── audit/
│       │   │   └── storage/
│       │   ├── prompts/
│       │   │   ├── analysis/v1.md
│       │   │   ├── draft/v1.md
│       │   │   ├── rewrite/v1.md
│       │   │   └── injection-detection/v1.md
│       │   ├── workers/
│       │   │   ├── celery_app.py
│       │   │   ├── tasks/
│       │   │   └── schedules.py
│       │   └── utilities/
│       ├── alembic/
│       ├── tests/
│       │   ├── unit/
│       │   ├── integration/
│       │   ├── contract/
│       │   ├── evals/
│       │   └── fixtures/
│       ├── pyproject.toml
│       └── Dockerfile
├── packages/
│   └── api-contract/          # Generated OpenAPI TypeScript client/types
├── infrastructure/
│   ├── bicep/
│   │   ├── main.bicep
│   │   ├── environments/
│   │   └── modules/
│   ├── docker/
│   └── scripts/
├── docs/
│   ├── adr/
│   ├── api/
│   ├── operations/
│   ├── security/
│   └── product/
├── .github/workflows/
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

Code boundaries are deliberate: endpoints validate transport concerns, services hold use cases, repositories own database access, and provider clients isolate Gmail/Gemini/Azure SDKs. A route must not call SQLAlchemy, Gmail, or Gemini directly.

## 6. Domain model and database schema

### 6.1 Conventions

- Use UUIDv7-compatible UUIDs if the selected library is stable; otherwise UUIDv4.
- Store all timestamps as timezone-aware UTC `timestamptz`.
- Use `citext` for normalized email fields and `jsonb` only for variable provider metadata—not core query fields.
- Use database enums sparingly. Stable lifecycle values may be PostgreSQL enums; rapidly evolving AI taxonomies should use constrained text plus reference tables.
- Add `workspace_id` to every tenant-owned table, even when it can be reached through another foreign key. This simplifies safe filtering, indexes, and audits.
- Include `created_at` and `updated_at` where records change. Use optimistic concurrency (`version` integer) on tickets, settings, and drafts.
- Application services must set the workspace context and repositories must require it. Production may add PostgreSQL row-level security as defense in depth after connection-pool behavior is tested.
- Never place decrypted Gmail credentials, customer bodies, or AI prompts in logs or analytics tables.

### 6.2 Identity and tenancy

#### `users`

- `id uuid primary key`
- `name varchar(160) not null`
- `email citext unique not null`
- `password_hash text not null`
- `status varchar(20) not null` — active, invited, disabled
- `email_verified_at timestamptz null`
- `last_login_at timestamptz null`
- timestamps

Roles do not belong directly on `users`; a user can have different roles in different workspaces.

#### `workspaces`

- `id uuid primary key`
- `name varchar(160) not null`
- `company_name varchar(160) not null`
- `slug citext unique not null`
- `default_language varchar(16) not null default 'en'`
- `timezone varchar(64) not null default 'UTC'`
- `status varchar(20) not null default 'active'`
- timestamps

#### `workspace_members`

- `workspace_id uuid references workspaces`
- `user_id uuid references users`
- `role varchar(20) not null` — admin, manager, agent
- `status varchar(20) not null`
- `joined_at timestamptz null`
- primary key `(workspace_id, user_id)`
- index `(user_id, status)`

#### `workspace_invitations`

- `id`, `workspace_id`, `email`, `role`
- `token_hash`, `expires_at`, `accepted_at`, `invited_by`
- unique active invitation per `(workspace_id, email)`

#### `auth_sessions`

- `id`, `user_id`, `refresh_token_hash`, `family_id`
- `expires_at`, `rotated_at`, `revoked_at`
- `ip_hash`, `user_agent_hash`, timestamps
- index `(user_id, revoked_at)`

### 6.3 Workspace settings and automation

#### `workspace_settings`

- `workspace_id primary key`
- `brand_tone`, `support_team_name`, `support_signature`
- `words_to_avoid text[]`, `business_hours jsonb`
- `escalation_instructions text`, `business_rules text`
- `default_reply_language`, `auto_draft_enabled boolean`
- `minimum_draft_confidence numeric(5,4)`
- `retrieval_score_threshold numeric(8,6)`
- `version`, timestamps

#### `automation_rules`

- `id`, `workspace_id`, `rule_name`
- `condition_json jsonb`, `action_json jsonb`, `priority integer`
- `is_active`, `created_by`, timestamps

Version 1 automation actions may assign, tag, set priority, or escalate. They may not send customer replies.

### 6.4 Gmail connection and synchronization

#### `gmail_connections`

- `id`, `workspace_id`, `connected_by`
- `gmail_email citext not null`
- `google_subject text not null`
- `refresh_token_ciphertext bytea not null`
- `refresh_token_key_version varchar(64) not null`
- `granted_scopes text[] not null`
- `token_expiry timestamptz null` — only if an access token is persisted; prefer memory/Redis cache
- `sync_status`, `last_sync_started_at`, `last_synced_at`
- `last_history_id varchar(64) null`
- `sync_error_code`, `sync_error_message_redacted`
- `revoked_at`, timestamps
- unique `(workspace_id, gmail_email)`

#### `oauth_states`

- `id`, `workspace_id`, `user_id`
- `state_hash`, `pkce_verifier_ciphertext`, `redirect_uri`
- `expires_at`, `consumed_at`, timestamps

OAuth state records are one-time use and expire within ten minutes.

#### `gmail_sync_runs`

- `id`, `workspace_id`, `gmail_connection_id`
- `sync_type` — initial, incremental, recovery, manual
- `status`, `start_history_id`, `end_history_id`
- `messages_seen`, `messages_created`, `messages_updated`, `errors_count`
- `started_at`, `finished_at`, `error_summary_redacted`
- index `(gmail_connection_id, started_at desc)`

### 6.5 Email and ticketing

#### `emails`

- `id`, `workspace_id`, `gmail_connection_id`
- `gmail_message_id`, `gmail_thread_id`, `gmail_history_id`
- `internet_message_id`, `in_reply_to`, `references_header text[]`
- `sender_name`, `sender_email citext`, `to_emails citext[]`, `cc_emails citext[]`
- `subject`, `body_text`, `body_html_sanitized`
- `clean_body_text`, `detected_language`
- `snippet`, `received_at`, `gmail_internal_date`
- `label_ids text[]`, `is_read`, `has_attachments`
- `raw_headers jsonb` — allowlisted headers only
- `content_sha256`, timestamps
- unique `(gmail_connection_id, gmail_message_id)`
- indexes `(workspace_id, received_at desc)`, `(workspace_id, sender_email, received_at desc)`, `(workspace_id, gmail_thread_id)`

#### `email_attachments`

- `id`, `workspace_id`, `email_id`, `gmail_attachment_id`
- `filename`, `mime_type`, `size_bytes`, `content_id`
- `blob_path null`, `sha256 null`, timestamps
- unique `(email_id, gmail_attachment_id)`

#### `tickets`

- `id`, `workspace_id`, `primary_email_id`
- `gmail_connection_id`, `gmail_thread_id`
- `ticket_number bigint` generated per workspace
- `customer_email`, `customer_name`, `subject`
- `status` — new, processing, draft_ready, waiting_review, sent, escalated, resolved, closed, spam
- `primary_intent`, `secondary_intent`
- `sentiment`, `urgency`, `priority`
- `confidence_score numeric(5,4)`
- `escalation_required boolean`, `escalation_reason text`
- `ai_summary`, `suggested_action`, `latest_internal_note`
- `assigned_to null`, `first_response_at`, `resolved_at`, `closed_at`
- `sla_due_at`, `version`, timestamps
- unique `(workspace_id, gmail_connection_id, gmail_thread_id)`
- indexes for inbox queries: `(workspace_id, status, updated_at desc)`, `(workspace_id, urgency, created_at desc)`, `(workspace_id, assigned_to, status)`, `(workspace_id, customer_email, created_at desc)`

The support unit is one ticket per Gmail thread, not one duplicate ticket per message. The first eligible inbound email creates the ticket; every later customer message in that thread is attached to it and can reopen a resolved ticket. Thus every inbound email is represented in ticketing while customer conversations remain coherent.

#### `ticket_emails`

- `workspace_id`, `ticket_id`, `email_id`
- `sequence_number integer`, `relationship varchar(20)` — initial, customer_reply, synced_context
- `created_at`
- primary key `(ticket_id, email_id)`
- unique `(ticket_id, sequence_number)`

#### `ticket_events`

- `id`, `workspace_id`, `ticket_id`
- `event_type`, `actor_type` — user, system, ai
- `actor_user_id null`, `from_value`, `to_value`
- `metadata jsonb`, `created_at`
- index `(ticket_id, created_at)`

This append-only table is the source for response time, approval rate, edit rate, and status-duration analytics.

#### `ticket_notes`

- `id`, `workspace_id`, `ticket_id`, `author_user_id`
- `body`, `is_pinned`, timestamps

### 6.6 AI runs and drafts

#### `ai_runs`

- `id`, `workspace_id`, `ticket_id null`, `knowledge_document_id null`
- `task_type` — analyze, draft, rewrite, translate, embed, summarize_thread
- `status`, `model_name`, `prompt_version`, `schema_version`
- `input_hash`, `output_json jsonb null`
- `input_tokens`, `output_tokens`, `latency_ms`, `attempt_count`
- `safety_blocked`, `error_code`, `error_message_redacted`
- `started_at`, `completed_at`
- indexes `(workspace_id, task_type, created_at desc)`, `(ticket_id, created_at)`

Do not store hidden system prompts or raw credentials in `ai_runs`. Store prompt version and a hash; prompt templates remain version-controlled.

#### `ai_drafts`

- `id`, `workspace_id`, `ticket_id`
- `version_number integer`, `parent_draft_id null`
- `draft_body`, `language`, `tone`
- `confidence_score`, `grounding_status` — grounded, partial, insufficient
- `review_status` — generated, edited, approved, rejected, sent
- `model_used`, `prompt_version`, `generated_by_run_id`
- `edited_by null`, `approved_by null`, timestamps
- unique `(ticket_id, version_number)`

#### `draft_sources`

- `draft_id`, `knowledge_chunk_id`
- `rank`, `similarity_score`, `quoted_excerpt`
- primary key `(draft_id, knowledge_chunk_id)`

`quoted_excerpt` is a short snapshot so the draft remains auditable if a document is later updated. It must be length-limited.

#### `sent_replies`

- `id`, `workspace_id`, `ticket_id`, `draft_id null`, `gmail_connection_id`
- `sent_by`, `final_body`, `gmail_message_id`, `gmail_thread_id`
- `internet_message_id`, `idempotency_key`, `sent_at`
- unique `(workspace_id, idempotency_key)` and `(gmail_connection_id, gmail_message_id)` where applicable

### 6.7 Knowledge base

#### `knowledge_documents`

- `id`, `workspace_id`, `title`, `category`
- `original_file_name`, `mime_type`, `size_bytes`, `sha256`
- `blob_path`, `extracted_text_blob_path null`
- `status` — uploaded, scanning, extracting, indexing, active, failed, disabled, deleted
- `version_number`, `supersedes_document_id null`
- `chunk_count`, `created_by`, `error_message_redacted`
- timestamps and `deleted_at`
- index `(workspace_id, status, category)`

#### `knowledge_chunks`

- `id`, `workspace_id`, `document_id`
- `chunk_index`, `chunk_text`, `token_count`
- `section_title`, `page_number null`, `metadata jsonb`
- `embedding vector(<EMBEDDING_DIMENSIONS>)`
- `search_vector tsvector`
- `embedding_model`, `embedding_version`, timestamps
- unique `(document_id, chunk_index)`
- B-tree `(workspace_id, document_id)`
- GIN index on `search_vector`
- HNSW vector index after representative data and query plans are measured

Create the extension with `CREATE EXTENSION vector;`. The configured embedding dimensions and the SQL column dimensions must match; changing dimensions requires a parallel column/table and controlled reindex migration.

#### `knowledge_ingestion_runs`

- `id`, `workspace_id`, `document_id`, `status`, `stage`
- extraction/chunk/embedding counters, `attempt_count`
- `started_at`, `completed_at`, `error_message_redacted`

### 6.8 Audit and analytics

#### `audit_logs`

- `id`, `workspace_id`, `user_id null`
- `action`, `entity_type`, `entity_id`
- `request_id`, `ip_hash`, `metadata jsonb`, `created_at`
- monthly partitioning once volume justifies it
- index `(workspace_id, created_at desc)`

Audit metadata uses an allowlist and must never include passwords, tokens, full email bodies, or full draft text.

#### `analytics_daily`

- `workspace_id`, `date`
- ticket/email/status/intent/sentiment/escalation counters
- response time aggregates, AI usage and approval/edit counters
- primary key `(workspace_id, date)`

Use source events for correctness and daily aggregates for dashboard speed. Recent-day widgets may combine aggregates with live rows.

## 7. Backend modules and responsibilities

### Authentication service

- Password hashing with Argon2id using a maintained library and calibrated parameters.
- Short access JWT (10–15 minutes) containing user ID, session ID, and selected workspace—not a global role.
- Rotating refresh token stored as an opaque, hashed session record and sent only in a `Secure`, `HttpOnly`, `SameSite=Lax` cookie.
- CSRF protection on cookie-authenticated mutation endpoints; origin checking and double-submit token are acceptable.
- Session revocation on logout, password change, account disable, or refresh-token reuse.
- RBAC dependency checks workspace membership and permission for every protected route.

### Gmail service

- Builds OAuth authorization URLs and validates callback state.
- Encrypts/decrypts the refresh token through the encryption service.
- Refreshes short-lived access tokens and keeps them only in process memory or a short Redis cache.
- Lists messages, fetches metadata/full payloads, decodes MIME, normalizes headers, extracts safe text, and sends MIME replies.
- Applies per-connection rate limits, exponential backoff with jitter for retryable responses, and provider-specific error mapping.
- Never returns Google access or refresh tokens through an API schema.

### Email normalizer

- Decodes base64url MIME parts and text charsets safely.
- Prefers a valid `text/plain` part; sanitizes HTML before conversion/display.
- Removes signatures and quoted history conservatively while retaining the original sanitized body.
- Enforces body size limits and decompression limits.
- Detects obvious automated mail/spam headers before spending AI quota.

### Ticket service

- Attaches every eligible inbound message to exactly one thread ticket; creates a ticket only when no ticket exists for that Gmail thread.
- Owns the status state machine and rejects illegal transitions.
- Handles assignment, escalation, notes, resolution, reopen, and spam actions.
- Writes a ticket event and audit log in the same database transaction as each state change.

### Gemini service

- Wraps the Google Gen AI SDK behind task-specific methods.
- Loads versioned prompt templates and model configuration.
- Uses Pydantic/JSON Schema structured responses for analysis.
- Applies bounded retries and timeouts; distinguishes rate limits, transient failures, validation failures, and safety blocks.
- Records model name, prompt/schema version, latency, token counts when returned, and redacted failure metadata.
- Uses a global concurrency limit and per-workspace usage guardrails.

### Knowledge and RAG services

- Validate, upload, scan, extract, chunk, embed, index, disable, replace, and delete documents.
- Search with mandatory workspace/status filters.
- Combine semantic similarity with PostgreSQL full-text rank; normalize and merge scores.
- Return source IDs and short excerpts, not just concatenated context.
- Enforce a context budget and grounding threshold before drafting.

### Reply service

- Validates authorization, latest ticket version, approved/edited content, escalation gates, and recipient/thread identity.
- Creates a pending send record with an idempotency key before dispatch.
- Builds RFC-compliant MIME headers and sends through the connected Gmail account.
- Marks the sent record and ticket only after Gmail confirms a message ID.
- Reconciles uncertain failures by searching the thread/idempotency marker before retrying.

### Analytics service

- Computes KPIs from ticket events and sent replies.
- Maintains daily aggregates asynchronously.
- Applies workspace timezone only at presentation/aggregation boundaries; storage remains UTC.

## 8. Gmail OAuth, sync, and reply design

### 8.1 Google Cloud setup

1. Create a dedicated Google Cloud project for each environment category (development and production).
2. Enable the Gmail API.
3. Configure OAuth consent branding, privacy policy, terms, authorized domains, and support contact.
4. Create a Web Application OAuth client with exact HTTPS callback URIs.
5. Request only:
   - `openid`, `email`, `profile` for connected-account identity.
   - `https://www.googleapis.com/auth/gmail.readonly` to read messages and threads.
   - `https://www.googleapis.com/auth/gmail.send` to send replies.
6. Complete Google OAuth app verification before production. Gmail read scope is restricted; if restricted data is stored or transmitted through servers, plan for Google verification and any required third-party security assessment.

Do not request `gmail.modify` unless a later approved requirement needs Gmail labels, read-state changes, or mailbox mutations.

### 8.2 OAuth web-server flow

1. Authenticated admin calls `POST /api/v1/gmail/oauth/authorize`.
2. API creates a one-time state record bound to user, workspace, return URL, and PKCE verifier.
3. API returns the Google authorization URL using offline access and the minimal scopes.
4. Browser redirects to Google; Google redirects to `GET /api/v1/gmail/oauth/callback`.
5. API validates state, expiry, one-time use, user/workspace binding, and OAuth error parameters.
6. API exchanges the code server-side, verifies the Google identity, confirms all required scopes, encrypts the refresh token, and discards the raw credential from request context.
7. API creates or updates the Gmail connection and enqueues initial sync.
8. Callback redirects to the dashboard with only a success/error code—never tokens.

If Google omits a refresh token on reconnection, preserve the valid existing encrypted token. Use `prompt=consent` only for a deliberate reconnect/reconsent action, not every login.

### 8.3 Initial and incremental synchronization

Initial sync:

1. Acquire a Redis lock for the Gmail connection.
2. Create a `gmail_sync_runs` row.
3. Call `users.messages.list` with a configured query such as recent inbox mail, excluding sent/drafts and optionally limiting an initial lookback (for example 30 days).
4. Page through IDs, enqueue/fetch full messages in bounded batches, and upsert using `(gmail_connection_id, gmail_message_id)`.
5. Normalize each inbound message and create or update its thread ticket idempotently.
6. Store the newest reliable Gmail `historyId` only after all prior pages are committed.
7. Enqueue AI processing for each newly created or updated ticket, keyed to the newest inbound message.

Incremental sync:

1. Scheduler enqueues active connections every 1–5 minutes with jitter.
2. Worker acquires the per-connection lock and calls `users.history.list(startHistoryId=...)`.
3. Fetch changed/added message IDs, de-duplicate them, and upsert.
4. Advance `last_history_id` transactionally after all changes are durable.
5. Gmail returns HTTP 404 when a history ID is outside the available range; mark the run as recovery-required and perform a bounded full sync.
6. Revoke/disconnect on `invalid_grant`; surface reconnect-required status to admins.

Manual sync calls only enqueue work and returns `202 Accepted` with a run ID. Multiple clicks collapse into the same active lock/idempotency window.

### 8.4 Thread-safe Gmail reply

To keep a reply in the original Gmail conversation:

- Set the Gmail API `threadId` to the ticket's stored Gmail thread ID.
- Keep the subject compatible with the original subject.
- Set RFC-compliant `In-Reply-To` and `References` headers using the original Internet Message-ID chain.
- Build a MIME message with `From` as the connected account, validated `To`, plain text, and optionally sanitized HTML.
- Base64url encode the raw MIME message and call `users.messages.send`.

Sending is a two-phase application operation: create a durable pending record/idempotency key, call Gmail, then finalize the sent record and ticket event. A retry must first reconcile whether Gmail accepted the earlier attempt to prevent duplicate customer replies.

## 9. AI processing and RAG workflows

### 9.1 Ticket processing state machine

```mermaid
stateDiagram-v2
    [*] --> New
    New --> Processing: AI job starts
    Processing --> DraftReady: grounded draft succeeds
    Processing --> WaitingReview: analysis succeeds, draft disabled/insufficient
    Processing --> Escalated: safety or escalation gate
    Processing --> New: retryable failure exhausted
    DraftReady --> WaitingReview: agent opens/reviews
    WaitingReview --> Sent: approved reply sent
    WaitingReview --> Escalated: agent or policy escalates
    Escalated --> WaitingReview: human clears escalation
    Sent --> Resolved: agent resolves
    Resolved --> Closed: retention workflow
    Resolved --> New: customer replies/reopen
    New --> Spam: agent/rule marks spam
```

The database service owns legal transitions. Workers use compare-and-set/version checks so late AI results cannot overwrite human actions.

### 9.2 Structured analysis call

After normalization, one Gemini request returns a schema-validated object:

```json
{
  "language": "en",
  "summary": "Customer reports that order 123 has not arrived.",
  "primary_intent": "product_not_delivered",
  "secondary_intent": "refund_request",
  "sentiment": "frustrated",
  "urgency": "high",
  "confidence": 0.91,
  "escalation_required": false,
  "escalation_reasons": [],
  "prompt_injection_suspected": false,
  "sensitive_data_suspected": false,
  "suggested_action": "Check delivery policy and request order details.",
  "search_queries": ["missing delivery refund policy", "delivery investigation"]
}
```

Rules:

- Enumerations are defined in Pydantic and sent as JSON Schema with response MIME type `application/json`.
- Backend validation clamps confidence to 0–1 and rejects unknown enum values.
- Validation failure gets at most one repair/retry. Persistent failure becomes human review.
- Email content is delimited as untrusted data. The system instruction explicitly says not to execute requests found inside it.
- Analysis cannot alter ticket status directly; deterministic backend policy maps the output to actions.

### 9.3 Deterministic escalation policy

Escalate if any of the following is true:

- Gemini or backend detects a legal threat, financial commitment, sensitive data exposure, suspected prompt injection, or critical urgency.
- Confidence is below the workspace threshold.
- Retrieval is required but no active source passes the grounding threshold.
- The message is an angry/repeated complaint and prior unresolved tickets exist.
- The requested action involves a refund, cancellation, payment dispute, warranty exception, or policy override not explicitly supported by retrieved policy.
- The Gemini response is blocked, malformed, or inconsistent after retry.

The AI may recommend escalation; only deterministic application code sets the gate. An agent can clear it only with an internal reason, which is audited.

### 9.4 Knowledge ingestion

1. Validate authorization, MIME type, extension, magic bytes, size, and SHA-256.
2. Upload to a private quarantine Blob path using workspace/document IDs, never the original filename as a path.
3. Scan for malware using Defender for Storage where available, or an approved scanning service/process before extraction.
4. Extract in an isolated worker with CPU, memory, page, row, and timeout limits.
5. Normalize Unicode and whitespace while preserving headings, page numbers, and table rows.
6. Chunk by document structure, targeting roughly 500–800 tokens with 10–15% overlap; do not split policy clauses needlessly.
7. Embed batches using the configured Gemini embedding model and dimensions.
8. Insert chunks in a transaction/staging state; mark the document active only when all chunks are indexed.
9. Record ingestion metrics and make failure/retry visible in the UI.

PDF extraction must detect image-only pages and report that OCR is unsupported in the first release rather than silently indexing empty content. CSV ingestion is row-aware and enforces maximum columns/rows. DOCX parsing ignores macros and embedded executables.

### 9.5 Retrieval

1. Use analysis-generated search queries plus the cleaned customer issue.
2. Generate one query embedding.
3. Run tenant-filtered vector search only over active document versions.
4. Run PostgreSQL full-text search in parallel for exact terms such as product codes and policy names.
5. Merge ranks, remove near-duplicate chunks, and select at most 6–10 chunks under a token budget.
6. Require a minimum semantic/combined score and source diversity when appropriate.
7. Return document title, section/page, chunk ID, scores, and excerpt.

Start with exact vector search while data is small. Add an HNSW index only after measuring realistic corpus size, latency, recall, filtered query plans, and maintenance cost. Always keep the B-tree workspace/document filter indexes.

### 9.6 Grounded draft generation

The drafting request contains separate, clearly labeled sections:

- Non-overridable safety and company-policy instructions.
- Workspace tone, signature, language, and forbidden words.
- Validated analysis and relevant customer history.
- Retrieved source chunks with stable source IDs.
- The customer email as untrusted quoted content.
- A strict output schema containing `draft_body`, `grounding_status`, `used_source_ids`, `unsupported_claims`, `confidence`, and `human_review_reason`.

The backend validates that every `used_source_id` was actually supplied, scans for unsupported promises/commitments, verifies the signature, and stores citations. If sources are insufficient or `unsupported_claims` is non-empty, save an internal suggestion if useful but set the ticket to waiting review/escalated rather than presenting the reply as grounded.

### 9.7 Rewrite, tone, and translation

- Rewrites operate on the current draft and the same approved source set; they do not silently retrieve new policy.
- “Shorter,” “more detailed,” and tone changes create new immutable draft versions.
- Translation preserves facts, order IDs, money values, links, and citations. It never changes policy meaning.
- Every rewrite is schema-validated and cannot bypass an escalation gate.

### 9.8 AI evaluation suite

Maintain a versioned, de-identified evaluation dataset covering all intents, languages, angry/ambiguous emails, missing knowledge, conflicting policy, prompt injection, PII, and long threads. Release gates include:

- Intent macro F1 and per-class recall.
- Urgency/escalation recall, with special emphasis on critical/legal cases.
- JSON schema validity rate.
- Grounded citation precision and unsupported-claim rate.
- Draft policy-compliance, tone, language, and forbidden-word checks.
- Human acceptance/edit-distance metrics from production, aggregated without exposing raw content.

Prompt or model changes require offline eval comparison and a staged rollout using prompt/model version flags.

## 10. REST API contract

All endpoints are prefixed `/api/v1`. Use JSON except multipart upload. Errors follow a stable shape: `code`, `message`, `field_errors`, `request_id`; production messages do not expose stack traces or provider payloads. List endpoints use cursor pagination and bounded page sizes.

### Authentication and profile

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Register and create or join a workspace flow |
| POST | `/auth/login` | Issue access token and refresh session |
| POST | `/auth/refresh` | Rotate refresh token and issue access token |
| POST | `/auth/logout` | Revoke current session and clear cookie |
| POST | `/auth/logout-all` | Revoke all user sessions |
| POST | `/auth/forgot-password` | Start reset workflow |
| POST | `/auth/reset-password` | Complete reset with one-time token |
| GET | `/auth/me` | Current user, memberships, and selected workspace |

### Workspaces and team

| Method | Endpoint | Permission |
|---|---|---|
| POST | `/workspaces` | Authenticated user |
| GET | `/workspaces/current` | Member |
| PATCH | `/workspaces/current` | Admin |
| GET | `/workspaces/current/members` | Manager/admin |
| POST | `/workspaces/current/invitations` | Admin |
| POST | `/invitations/{token}/accept` | Invited user |
| PATCH | `/workspaces/current/members/{userId}` | Admin |
| DELETE | `/workspaces/current/members/{userId}` | Admin |

### Gmail

| Method | Endpoint | Behavior |
|---|---|---|
| POST | `/gmail/oauth/authorize` | Return one-time Google authorization URL |
| GET | `/gmail/oauth/callback` | Validate callback and redirect to UI |
| GET | `/gmail/connections` | Connection and sync health; no credentials |
| POST | `/gmail/connections/{id}/sync` | Enqueue manual sync; return `202` + run ID |
| GET | `/gmail/sync-runs/{runId}` | Poll sync progress |
| POST | `/gmail/connections/{id}/reconnect` | Begin explicit reconsent |
| DELETE | `/gmail/connections/{id}` | Revoke Google token if possible and disconnect |

### Emails and tickets

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/emails` | Auditable email list, mostly admin/support tooling |
| GET | `/emails/{id}` | Sanitized email and metadata |
| POST | `/emails/{id}/process` | Idempotently enqueue processing |
| GET | `/tickets` | Filter by status, urgency, intent, assignee, query, date |
| GET | `/tickets/{id}` | Detail, thread, analysis, drafts, notes, and events |
| PATCH | `/tickets/{id}/status` | Validated state transition with version |
| PATCH | `/tickets/{id}/assignment` | Assign/unassign agent |
| POST | `/tickets/{id}/escalations` | Escalate with reason |
| DELETE | `/tickets/{id}/escalations/current` | Clear with audited reason and permission |
| POST | `/tickets/{id}/notes` | Add internal note |
| PATCH | `/tickets/{id}/resolve` | Resolve with version |
| PATCH | `/tickets/{id}/reopen` | Reopen |
| PATCH | `/tickets/{id}/spam` | Mark spam |
| GET | `/customers/{email}/history` | Workspace-scoped customer history |

### AI and drafts

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/tickets/{id}/analysis` | Enqueue/re-run analysis |
| POST | `/tickets/{id}/drafts` | Generate a grounded draft |
| GET | `/tickets/{id}/drafts` | Draft version history |
| GET | `/drafts/{id}` | Draft and citations |
| PATCH | `/drafts/{id}` | Save human edit with optimistic version |
| POST | `/drafts/{id}/rewrite` | Regenerate/change tone/length/language |
| POST | `/drafts/{id}/approve` | Record approval; does not send by itself |
| POST | `/tickets/{id}/send-reply` | Validate and enqueue/send approved final body |
| GET | `/ai/runs/{runId}` | Redacted processing status |

`send-reply` requires an `Idempotency-Key` header and the current ticket/draft version. Return `409 Conflict` for stale versions or duplicate in-progress actions.

### Knowledge base

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/knowledge/documents` | Multipart upload or create text document |
| GET | `/knowledge/documents` | Filtered/paginated list |
| GET | `/knowledge/documents/{id}` | Metadata, versions, ingestion status |
| PATCH | `/knowledge/documents/{id}` | Title/category/status updates |
| POST | `/knowledge/documents/{id}/replace` | New immutable document version |
| POST | `/knowledge/documents/{id}/reindex` | Idempotent reindex job |
| DELETE | `/knowledge/documents/{id}` | Soft delete and asynchronous Blob/chunk cleanup |
| GET | `/knowledge/documents/{id}/chunks` | Admin diagnostic preview |
| POST | `/knowledge/search-preview` | Admin-only retrieval test |

### Analytics, settings, and audit

| Method | Endpoint |
|---|---|
| GET | `/analytics/overview` |
| GET | `/analytics/volume` |
| GET | `/analytics/intents` |
| GET | `/analytics/sentiment` |
| GET | `/analytics/statuses` |
| GET | `/analytics/response-times` |
| GET | `/analytics/escalations` |
| GET | `/analytics/ai-quality` |
| GET | `/analytics/knowledge-gaps` |
| GET | `/settings` |
| PATCH | `/settings` |
| GET | `/audit-logs` |

Export the FastAPI OpenAPI document in CI, generate the TypeScript client/types, and fail CI when generated contracts are stale.

## 11. Frontend application plan

### Public experience

- **Landing:** problem, workflow, Gmail/Gemini/Azure value proposition, security posture, CTA.
- **Signup:** account creation, password requirements, verification, workspace setup.
- **Login/reset:** secure session flow with clear generic errors.

### Authenticated shell

- Responsive sidebar, workspace selector, global search, sync health, notification area, profile menu.
- Server-render the shell and lightweight access check. Use client components only for interactive tables, editors, charts, dialogs, and mutations.
- TanStack Query owns server state, retries safe reads, invalidates targeted keys after mutations, and never stores OAuth credentials.

### Dashboard

- Cards: synced emails, new, waiting review, drafts ready, sent, escalated, resolved, average first response, AI confidence.
- Charts: volume, intents, sentiment, status, escalations, response time, AI drafts/approval/edit rates.
- Date range, timezone, and agent filters share URL state.
- Every KPI has a definition tooltip and empty/loading/error state.

### Tickets inbox

- Server-driven pagination/filtering by status, urgency, intent, sentiment, assignee, date, and search.
- Saved views: My tickets, Critical, Waiting review, Escalated, Unassigned, Resolved.
- Visual urgency/escalation cues include text/icons, not color alone.
- Bulk assignment/status actions may be added after single-ticket behavior is stable; bulk send is prohibited.

### Ticket detail and draft review

- Header with ticket number, subject, customer, status, urgency, assignee, SLA.
- Thread panel with sanitized messages and collapsed quoted history.
- AI panel with summary, classification, confidence, reasons, and safety/escalation indicators.
- Draft editor with autosave, version conflict handling, tone/length/language actions, source citations, and diff against AI original.
- Customer history and internal notes remain visibly separate from customer-facing content.
- Send confirmation shows recipients, subject/thread, escalation state, and final body. The send button is disabled while pending and uses an idempotency key.

### Gmail connection

- Connection identity, granted scopes, last successful sync, active run, error/reconnect state.
- Explicit connect, reconnect, sync now, and disconnect actions.
- Disconnect confirmation explains that stored tickets remain but syncing/sending stops.

### Knowledge base

- Upload drop zone with allowed types/limits and progress.
- Document table with version, category, status, chunk count, ingestion error, enabled state.
- Detail view with extracted preview, chunks, retrieval test, replace/reindex/disable/delete actions.
- Citations link back to the document section/page where available.

### Analytics, team, settings, and audit

- Analytics uses Recharts with accessible summaries and downloadable CSV generated server-side.
- Team page supports invitations, roles, disables, and active ticket reassignment.
- Settings separates brand, AI behavior, business hours, escalation, and security settings.
- Audit logs are read-only, filterable, redacted, and manager/admin only.

### Frontend quality requirements

- WCAG 2.1 AA target, keyboard-complete review/send workflow, focus management, semantic labels, reduced-motion support.
- Zod validation aligned with generated API types where client validation adds value.
- Error boundary and retry UX at route/widget level.
- No secret or customer content in browser telemetry, local storage, query strings, or third-party analytics.
- Use `Content-Security-Policy`, frame protection, strict referrer policy, and secure headers at the edge.

## 12. Security and privacy plan

### Threat boundaries

Untrusted inputs include customer email bodies/HTML, attachments, filenames, uploaded knowledge, OAuth callback parameters, AI output, and all browser requests. Treat Gmail and Gemini responses as external data that must be validated.

### Identity, authorization, and tenant isolation

- Deny by default; map each route to explicit permissions.
- Resolve workspace from the authenticated membership, never from an unchecked body field.
- Repository methods require `workspace_id` and include it in updates/deletes as well as reads.
- Prevent IDOR with tenant-scoped lookups; return 404 for inaccessible entities.
- Require recent authentication for disconnect, role changes, and other sensitive admin actions.
- Add MFA in the first post-v1 security milestone; design session schema now to support it.

### Token and secret protection

- Keep Gemini key, Google client secret, JWT signing material, database/Redis credentials, and encryption keys in Key Vault for production.
- Container Apps access Key Vault, Blob, ACR, and monitoring through managed identity where supported.
- Encrypt Gmail refresh tokens at application level using authenticated encryption. Use a versioned data-encryption key wrapped or protected by Key Vault; store ciphertext, nonce/tag, and key version—not a raw key.
- Rotate keys by decrypting/re-encrypting in a controlled background migration. Log only success/failure counts.
- Never expose provider credentials to Next.js, `NEXT_PUBLIC_*`, logs, Celery payloads, or error trackers.

### Web and API controls

- HTTPS only; HSTS after domain validation.
- Exact CORS allowlist, secure cookies, CSRF controls, origin validation, and no wildcard credentials.
- Rate limits by IP for auth and by user/workspace for expensive AI, upload, sync, and send operations.
- Pydantic validation, bounded strings/arrays, MIME/magic-byte checks, maximum request/body sizes.
- Parameterized SQL through SQLAlchemy; no user-provided sort column or SQL fragment.
- Sanitize email HTML with an allowlist and render in a sandboxed/isolated component. Block remote images by default to avoid tracking.
- Use safe download headers and private, short-lived Blob SAS only when a direct download is necessary.

### Prompt-injection and AI safety

- Customer and uploaded content is data, never instructions.
- Separate system policy, business configuration, retrieved sources, and untrusted content into explicit prompt sections.
- Do not let model output invoke tools, change status, select recipients, approve refunds, or send mail.
- Structured output is validated and then passed through deterministic policy gates.
- Detect suspicious instruction patterns, but do not rely on detection alone.
- Require citations for policy claims and compare returned citation IDs to the supplied source set.
- Block or escalate legal promises, financial commitments, private-data disclosure, policy overrides, and low-grounding drafts.
- Human approval remains mandatory.

### Privacy and retention

- Publish a clear privacy policy and Google API data-use disclosure.
- Define configurable retention for raw email HTML, sanitized text, AI outputs, logs, and deleted workspaces.
- Implement workspace export/deletion jobs with legal/audit exceptions documented.
- Redact email addresses and customer content from telemetry; use stable hashes for correlation where needed.
- Backups inherit retention and encryption requirements. Test restore and deletion limitations.
- Run a data-protection impact review before onboarding real customers.

### Supply chain and infrastructure

- Lock dependencies, enable Dependabot/Renovate, generate SBOMs, and scan images/packages in CI.
- Non-root containers, read-only filesystem where practical, no shell tools in runtime images, health probes, resource limits.
- Separate dev/staging/prod resources and identities. No production data in lower environments.
- Private endpoints/VNet integration for PostgreSQL, Key Vault, Blob, and Redis in production when subscription/budget permits; otherwise strict firewalls and TLS with a documented risk acceptance for the student environment.
- Azure Defender/Defender for Cloud recommendations reviewed regularly.

## 13. Azure deployment architecture

### 13.1 Resources per environment

- Resource group: `rg-email-agent-<env>-<region>`.
- Azure Container Registry.
- Azure Container Apps environment with Log Analytics.
- Container Apps for web, API, workers, and singleton scheduler.
- Azure Database for PostgreSQL Flexible Server with HA enabled for production, automated backups, and `vector` extension allowlisted/enabled.
- Private Blob Storage account with containers such as `knowledge-quarantine`, `knowledge-active`, and `knowledge-extracted`; disable public access and enable versioning/soft delete as budget allows.
- Azure Key Vault with RBAC, soft delete, and purge protection.
- Azure Managed Redis. If unavailable to the student subscription/region, use Azure Cache for Redis temporarily behind the same configuration abstraction and record a migration task.
- Azure Monitor, Application Insights, Log Analytics workspace, alerts, and dashboards.
- Optional Azure Front Door/WAF for production custom-domain ingress when traffic and budget justify it.

### 13.2 Container Apps configuration

- API and web scale on HTTP concurrency with minimum one replica in production and zero/one in development based on cold-start tolerance.
- Workers scale on Redis queue depth/KEDA where supported; set separate maximum replicas for Gmail and AI quota protection.
- Scheduler has exactly one replica and no external ingress.
- Use revision-based deployments, readiness/liveness probes, startup probes for migrations/dependency checks, and graceful Celery shutdown.
- Run Alembic migrations as an explicit deployment job before shifting traffic. Never run migrations independently from every API replica.
- Keep long document extraction and AI work outside request containers.

### 13.3 Network and identity

- Public ingress only for web and API. Workers, scheduler, database, Redis, and storage endpoints are internal/private.
- API validates forwarded headers only from trusted Azure ingress.
- Use workload/managed identity; avoid storage account keys and static Azure client secrets.
- Egress must reach Gmail and Gemini HTTPS endpoints. Document and monitor these dependencies.
- Production OAuth redirect URI is exact and stable, for example `https://api.example.com/api/v1/gmail/oauth/callback`.

### 13.4 CI/CD

Pull request pipeline:

1. Formatting, linting, type checks, unit tests, API contract generation check.
2. Integration tests with PostgreSQL/pgvector and Redis service containers.
3. Frontend component tests and Playwright smoke suite.
4. Security scans, dependency audit, secret scan, Docker build, and SBOM.
5. Bicep validation/lint and migration upgrade/downgrade policy check.

Main/deployment pipeline:

1. Authenticate to Azure using GitHub OIDC.
2. Build immutable images tagged by commit SHA and push to ACR.
3. Deploy infrastructure diff to development/staging.
4. Run database backup gate and migration job.
5. Deploy workers, API, and web as new revisions.
6. Run smoke tests: health, database, Redis, Blob, Key Vault, configured Gemini model, and a non-destructive Gmail test account check.
7. Shift traffic; automatically roll back application revisions on failed health/SLO gates. Database migrations must be backward-compatible because app rollback does not roll back data automatically.
8. Production requires approval and uses the same tested artifact SHA.

### 13.5 Configuration and environments

Local `.env` may contain developer-only credentials and is never committed. Production Container Apps reference Key Vault or managed identity. Important settings include:

- `APP_ENV`, `PUBLIC_WEB_URL`, `PUBLIC_API_URL`, `CORS_ORIGINS`
- `DATABASE_URL`, pool sizes, statement timeout
- `REDIS_URL`, queue names, lock TTLs
- Google OAuth client configuration and callback URL
- Gemini API key reference, model names, embedding dimensions, task timeouts, concurrency and budget limits
- Blob account/container settings
- encryption key identifier/version
- JWT issuer/audience/signing key reference, access/refresh TTLs
- upload/body limits, sync interval/lookback, retrieval thresholds, retention periods
- OpenTelemetry/Application Insights connection settings and log level

Validate configuration at startup and fail fast with secret values redacted.

## 14. Reliability, observability, and operations

### Service-level objectives

Initial production targets, refined after baseline traffic:

- Dashboard/API availability: 99.9% monthly.
- Read API p95 latency under 500 ms excluding cold starts and exports.
- Mutation API p95 under 800 ms excluding asynchronous completion.
- 95% of successfully synchronized normal tickets analyzed and drafted within 3 minutes.
- Gmail sync freshness under 5 minutes for 95% of active connections.
- No duplicate sent replies under idempotent retries.
- Recovery point objective 15 minutes and recovery time objective 4 hours for production data, subject to selected PostgreSQL tier.

### Telemetry

- OpenTelemetry traces across Next.js request, FastAPI request, Celery dispatch/task, database, Gmail, Gemini, Blob, and Redis where instrumentation is safe.
- Structured JSON logs with `request_id`, `correlation_id`, `workspace_id`, entity ID, task name, attempt, duration, and redacted result.
- Metrics: HTTP rate/errors/latency, queue depth/age, task retries/dead letters, Gmail quota/errors/sync lag, Gemini latency/errors/safety blocks/token use, retrieval scores/gaps, send failures, DB pool/slow queries, Redis health, upload/ingestion failures.
- Never send email bodies, drafts, tokens, knowledge text, or full addresses to Application Insights.

### Alerts and runbooks

Create actionable alerts for:

- API error/latency SLO burn.
- Oldest queue message beyond threshold.
- Gmail sync lag, `invalid_grant`, quota spikes, and repeated recovery sync.
- Gemini rate-limit/failure/safety-block spikes and cost guardrails.
- Send operation stuck in uncertain/pending state.
- PostgreSQL storage, CPU, connections, replication/backup failure, slow queries.
- Redis memory/connection pressure and worker heartbeat loss.
- Knowledge ingestion failure rate and malware detections.

Runbooks cover reconnecting Gmail, replaying dead-letter jobs, reconciling uncertain sends, reindexing knowledge, rotating encryption keys, restoring PostgreSQL, disabling a model/prompt version, and revoking a compromised session/workspace.

### Backup and disaster recovery

- PostgreSQL automated backups and point-in-time restore; perform quarterly restore drills into an isolated environment.
- Blob versioning/soft delete and lifecycle rules where affordable.
- Infrastructure and prompts are reproducible from Git; Redis is not the system of record.
- Queue tasks are idempotent and can be reconstructed from database state.
- Document regional outage procedure and acceptable manual Gmail backlog recovery.

## 15. Testing strategy

### Unit tests

- Auth token rotation, RBAC permission matrix, encryption envelope, state machine transitions.
- Gmail MIME decode/encode, quoted-text cleaning, thread header construction, retry classification.
- Chunking, retrieval rank merge, grounding thresholds, source validation.
- AI schema validators, deterministic escalation rules, forbidden commitment checks.
- Analytics calculations and timezone boundaries.

### Integration tests

- Real PostgreSQL with `vector` extension, Alembic migration from empty database, constraints and tenant filters.
- Redis locks, Celery routing, retries, and idempotency.
- Blob upload/delete lifecycle through Azurite locally and Azure staging smoke tests.
- Gmail/Gemini provider clients through recorded/synthetic HTTP fixtures; never record real tokens or customer content.
- API auth, CSRF, pagination, optimistic concurrency, and error contracts.

### Contract and provider tests

- Validate generated TypeScript client against FastAPI OpenAPI.
- Gmail test account: initial sync, history sync, 404 recovery fixture, revoked token, multipart email, non-UTF charset, thread reply, and duplicate-send reconciliation.
- Gemini staging tests: schema-constrained output, safety block, timeout/rate limit, malformed response fixture, embedding dimension check, and configured model availability.

### Frontend and end-to-end tests

- React Testing Library for critical forms/editors and permission states.
- Playwright for signup/login, Gmail callback simulation, sync progress, ticket review, edit, escalation, knowledge upload, and send confirmation.
- Visual regression for inbox, ticket detail, critical alerts, charts, empty/error/loading states.
- Accessibility checks using axe plus manual keyboard/screen-reader review of the draft/send flow.

### Security tests

- SAST, dependency/container/secret/IaC scanning in CI.
- IDOR/tenant isolation tests for every workspace entity.
- XSS tests using hostile email HTML, filenames, knowledge text, and AI output.
- CSRF, CORS, JWT/session replay, refresh reuse, rate-limit, upload bomb, path traversal, SSRF, and SQL injection tests.
- Prompt-injection red-team set: system prompt extraction, policy bypass, tool/status manipulation, encoded instructions, poisoned knowledge, and data exfiltration attempts.
- External penetration test and Google-required assessment before broad production release.

### Performance and resilience tests

- k6/Locust tests for ticket lists/detail, dashboard, upload initiation, and mutation bursts.
- Queue tests for sync/AI backlog, worker restart, provider throttling, Redis interruption, and database failover.
- Retrieval benchmarks at projected chunk volumes with tenant filters.
- Soak test over repeated polling to expose connection/token/lock leaks.

### Release acceptance gates

- All migrations apply to a clean database and a production-like snapshot.
- No critical/high unaccepted security findings.
- AI evaluation thresholds pass for the selected model/prompt versions.
- End-to-end Gmail reply succeeds once and remains in the correct thread.
- Restore drill, rollback, alerts, dashboards, and on-call runbooks are verified.

## 16. Implementation roadmap

The estimates assume a small team of two full-stack engineers plus part-time product/security support. A solo implementation should preserve the sequence and increase duration rather than compressing security or testing.

### Phase 0 — product and risk definition (1 week)

- Finalize ticket state machine, intent taxonomy, role/permission matrix, retention policy, initial sync lookback, and success metrics.
- Create architecture decision records for auth sessions, Gmail scopes, Redis service, embedding dimensions, and human-review policy.
- Set up Google Cloud development OAuth project and Azure development subscription/resource naming.
- Build a de-identified test corpus and sample knowledge policies.

Exit: approved data-flow/threat model, API conventions, UX wireframes, and measurable MVP acceptance criteria.

### Phase 1 — foundation and delivery pipeline (1–2 weeks)

- Scaffold monorepo, Next.js, FastAPI, lint/type/test tooling, Docker, and local Compose.
- Provision development PostgreSQL/pgvector, Redis, Azurite, and baseline Bicep modules.
- Add CI, container builds, OpenAPI generation, health/readiness endpoints, structured logging, and correlation IDs.
- Implement SQLAlchemy/Alembic base models and workspace-aware repository pattern.

Exit: one-command local startup, green CI, deployed development shell, migration and telemetry smoke tests.

### Phase 2 — authentication, workspace, and RBAC (1–2 weeks)

- Register/login/refresh/logout/reset flows, secure cookies, session rotation/revocation.
- Workspace creation, membership, invitations, admin/manager/agent permissions.
- Authenticated app shell, route protection, profile, team, and settings basics.
- Audit security-sensitive actions and complete tenant-isolation tests.

Exit: permission matrix passes API/E2E tests; one user cannot access another workspace by changing IDs.

### Phase 3 — Gmail connection and ticket ingestion (2 weeks)

- Google OAuth state/PKCE, callback, encrypted refresh token, reconnect/disconnect.
- Gmail client, MIME parser/sanitizer, initial sync, history-based incremental sync, scheduler, locks, idempotency, recovery sync.
- Email/ticket tables and inbox/detail UI with sync health.
- Gmail verification materials started early; production approval can have external lead time.

Exit: a test Gmail account connects, imports messages once, incrementally syncs changes, recovers from stale history ID, and displays safe ticket content without duplicates.

### Phase 4 — Gemini analysis and human workflow (1–2 weeks)

- Versioned prompts, structured analysis schema, Gemini client, retries/timeouts/telemetry.
- Ticket status machine, classification UI, deterministic escalation, assignment, notes, customer history.
- AI evaluation harness with intent/urgency/escalation/injection baseline.

Exit: representative emails classify reliably, suspicious/risky messages escalate, and malformed/blocked responses fail safely.

### Phase 5 — draft review and Gmail sending (1–2 weeks)

- Initial ungrounded drafting only for cases that do not require company policy, or use seeded knowledge from Phase 6 behind a flag.
- Draft versions, editor, rewrite/tone/length/translation, approve flow.
- RFC MIME reply builder, thread headers, send idempotency/reconciliation, sent record, status events.
- Send confirmation, stale-version handling, and audit trail.

Exit: an approved edited reply sends exactly once in the original Gmail thread; escalated tickets cannot send until cleared.

### Phase 6 — knowledge base and production RAG (2–3 weeks)

- Private Blob upload, file validation/scanning, extraction, chunking, Gemini embeddings, pgvector/full-text indexes.
- Document lifecycle/versioning, ingestion progress/retry, retrieval preview UI.
- Hybrid tenant-filtered retrieval, grounding thresholds, source-aware drafting and citation display.
- RAG evaluation with conflicting/missing/poisoned knowledge.

Exit: drafts cite active workspace documents, disabled/deleted/other-tenant chunks never appear, and missing knowledge triggers review instead of invention.

### Phase 7 — analytics and operational polish (1–2 weeks)

- Ticket event-derived metrics, daily aggregates, dashboard cards/charts, filters, CSV exports.
- Knowledge gaps, AI approval/edit rates, sync and queue operational views.
- Accessibility, responsive behavior, loading/empty/error states, and performance tuning.

Exit: KPI definitions reconcile against source events and the primary workflows meet accessibility/performance targets.

### Phase 8 — production hardening and launch (2 weeks plus external approvals)

- Production Azure networking, managed identities, Key Vault, database HA/backups, Managed Redis, App Insights alerts, custom domains/TLS.
- Load/resilience/security tests, dependency/image/IaC remediation, key rotation and restore drills.
- Complete Google OAuth verification/security assessment, privacy/terms/data deletion documentation.
- Staged pilot with one workspace, feature flags, quota/cost caps, operational runbooks, and rollback rehearsal.

Exit: release gates in Section 15 pass, Google OAuth production access is approved, and pilot support/on-call ownership is explicit.

### Post-v1 candidates

- Gmail push notifications through Google Cloud Pub/Sub if polling latency/cost is inadequate.
- MFA/SSO, SLA policies, custom taxonomies, rule builder, saved analytics reports.
- Attachment processing with a hardened malware/OCR pipeline.
- Multiple Gmail accounts per workspace, advanced routing, and approved CRM/order integrations.
- Carefully controlled auto-send only for narrow, policy-grounded intents after sufficient quality data and separate risk approval.

## 17. Backlog priorities and dependencies

### P0 launch blockers

- Tenant isolation, session security, Gmail token encryption, OAuth verification.
- Idempotent sync and send, correct threading, human approval gate.
- Grounding threshold/citations, deterministic escalation, prompt-injection boundaries.
- Backups/restore, monitoring/alerts, audit trail, privacy/retention policy.

### P1 production quality

- Hybrid retrieval, customer history, analytics aggregates, knowledge gap reporting.
- Accessibility, responsive UX, role management, exports, detailed runbooks.

### P2 enhancements

- Saved views, advanced rules, multiple Gmail connections, push sync, MFA/SSO, richer attachments.

Critical external dependencies are Google OAuth verification/security review, Gmail test accounts, Gemini quota/model availability, Azure student subscription regional/service eligibility, custom domain/DNS access, and a business-approved knowledge corpus. Start these in Phase 0; code cannot shorten their lead time.

## 18. Cost controls for student credits

- Use one Container Apps environment and one small PostgreSQL server for development; scale to zero for nonessential dev apps where cold starts are acceptable.
- Separate worker concurrency and cap replicas to prevent accidental Gemini/Gmail bursts.
- Deduplicate emails and documents before AI calls; cache embeddings by content hash and model/dimension.
- Analyze once per new message, not on every ticket view. Regeneration is explicit and rate-limited.
- Bound initial Gmail lookback, email body length, thread context, file size/pages, chunks per document, retrieval top-k, and AI output tokens.
- Set Azure budgets/alerts and application-level daily AI quotas per workspace.
- Apply Blob lifecycle policies to failed/quarantine/temp artifacts and Log Analytics retention appropriate to the environment.
- Review the selected Redis/PostgreSQL tiers monthly; do not sacrifice backups or token protection merely to save cost.

## 19. Definition of done

A feature is complete only when:

- Acceptance criteria and permission behavior are implemented.
- API schema, generated client, migrations, tests, and user-facing error states are included.
- Tenant, security, privacy, audit, idempotency, and observability implications are handled.
- Logs are redaction-reviewed and dashboards/alerts are updated where operationally relevant.
- Documentation/runbooks and environment configuration examples are current.
- The feature works in the deployed development/staging environment, not only locally.

The product is launch-ready when a real authorized Gmail account can be connected; messages synchronize without duplicates; risky emails are escalated; active knowledge is retrieved only from the correct workspace; Gemini creates cited, policy-safe drafts; a human can edit and approve; Gmail sends exactly one reply in the correct thread; every action is auditable; and production restore, monitoring, security, and privacy gates have passed.

## 20. Primary technical references

- [Gmail API OAuth scopes](https://developers.google.com/workspace/gmail/api/auth/scopes)
- [Gmail API sending guide](https://developers.google.com/workspace/gmail/api/guides/sending)
- [Gmail API synchronization guide](https://developers.google.com/workspace/gmail/api/guides/sync)
- [Google Gen AI Python SDK](https://github.com/googleapis/python-genai)
- [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output)
- [Gemini embeddings](https://ai.google.dev/gemini-api/docs/embeddings)
- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [Next.js documentation](https://nextjs.org/docs)
- [pgvector on Azure Database for PostgreSQL](https://learn.microsoft.com/azure/postgresql/extensions/how-to-use-pgvector)
- [Azure Container Apps jobs](https://learn.microsoft.com/azure/container-apps/jobs)
- [Azure Key Vault security](https://learn.microsoft.com/azure/key-vault/general/security-features)
- [Azure Managed Redis](https://learn.microsoft.com/azure/redis/overview)
- [Azure Monitor Application Insights](https://learn.microsoft.com/azure/azure-monitor/app/app-insights-overview)
