export type UserRole = "admin" | "manager" | "agent";

export type User = {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  workspace_id: string | null;
  created_at: string;
  updated_at: string;
};

export type TokenResponse = {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  user: User;
};

export type Workspace = {
  id: string;
  name: string;
  company_name: string;
  brand_tone: string;
  support_signature: string | null;
  default_language: string;
  created_at: string;
  updated_at: string;
};

export type GmailConnectResponse = {
  authorization_url: string;
  expires_in: number;
  scopes: string[];
};

export type GmailStatus = {
  connected: boolean;
  gmail_email: string | null;
  sync_status: string | null;
  token_expiry: string | null;
  last_synced_at: string | null;
  scopes: string[];
};

export type GmailSyncResponse = {
  fetched: number;
  created_emails: number;
  created_tickets: number;
  skipped_existing: number;
  errors: string[];
};

export type Ticket = {
  id: string;
  workspace_id: string;
  email_id: string;
  customer_email: string;
  status: string;
  intent: string | null;
  secondary_intent: string | null;
  sentiment: string | null;
  urgency: string | null;
  confidence_score: number | null;
  escalation_required: boolean;
  escalation_reason: string | null;
  assigned_to: string | null;
  ai_summary: string | null;
  internal_note: string | null;
  created_at: string;
  updated_at: string;
  subject: string;
  sender_name: string | null;
  sender_email: string;
  snippet: string | null;
  body_text: string | null;
  received_at: string;
};

export type AiDraft = {
  id: string;
  ticket_id: string;
  draft_body: string;
  tone: string | null;
  confidence_score: number | null;
  model_used: string;
  sources_used: Array<Record<string, string>>;
  created_at: string;
  updated_at: string;
};

export type AiProcessResponse = {
  ticket: Ticket;
  draft: AiDraft;
};

export type SentReply = {
  id: string;
  ticket_id: string;
  sent_by: string | null;
  final_body: string;
  gmail_message_id: string;
  gmail_thread_id: string;
  sent_at: string;
  created_at: string;
  updated_at: string;
};

export type KnowledgeDocument = {
  id: string;
  workspace_id: string;
  title: string;
  file_name: string | null;
  file_url: string | null;
  content_text: string;
  category: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  chunk_count: number;
};

export type KnowledgeCreateResponse = {
  document: KnowledgeDocument;
  chunk_count: number;
};

export type KnowledgeChunk = {
  id: string;
  document_id: string;
  document_title: string;
  chunk_text: string;
  similarity: number;
  metadata: Record<string, string | number | boolean | null>;
};

export type AnalyticsOverview = {
  total_emails_synced: number;
  total_tickets: number;
  new_tickets: number;
  pending_review: number;
  drafts_ready: number;
  sent_replies: number;
  escalated_tickets: number;
  resolved_tickets: number;
  average_response_time_minutes: number | null;
  ai_confidence_average: number | null;
  ai_drafts_count: number;
};

export type AnalyticsBucket = {
  label: string;
  count: number;
  percentage: number;
};

export type AnalyticsTimePoint = {
  date: string;
  count: number;
};

export type ResponseTimePoint = {
  date: string;
  average_minutes: number;
};

export type EscalationAnalytics = {
  total: number;
  critical_or_high: number;
  by_day: AnalyticsTimePoint[];
  reasons: AnalyticsBucket[];
};

export type RegisterPayload = {
  name: string;
  email: string;
  password: string;
};

export type LoginPayload = {
  email: string;
  password: string;
};

export type PasswordResetRequestPayload = {
  email: string;
};

export type PasswordResetRequestResponse = {
  message: string;
  reset_url: string | null;
};

export type PasswordResetConfirmPayload = {
  token: string;
  password: string;
};

export type MessageResponse = {
  message: string;
};

export type WorkspaceCreatePayload = {
  name: string;
  company_name: string;
  brand_tone: string;
  support_signature?: string | null;
  default_language: string;
};

type ApiRequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  token?: string | null;
};

const DEFAULT_API_BASE_URL = "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function getApiBaseUrl(): string {
  return (process.env.NEXT_PUBLIC_API_BASE_URL ?? DEFAULT_API_BASE_URL).replace(/\/+$/, "");
}

export function buildApiUrl(path: string, baseUrl = getApiBaseUrl()): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${baseUrl.replace(/\/+$/, "")}${normalizedPath}`;
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const headers = new Headers({ Accept: "application/json" });

  if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  if (options.token) {
    headers.set("Authorization", `Bearer ${options.token}`);
  }

  const response = await fetch(buildApiUrl(path), {
    method: options.method ?? "GET",
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });

  if (!response.ok) {
    throw new ApiError(await getErrorMessage(response), response.status);
  }

  return (await response.json()) as T;
}

export function register(payload: RegisterPayload): Promise<User> {
  return apiRequest<User>("/auth/register", {
    method: "POST",
    body: payload,
  });
}

export function login(payload: LoginPayload): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/auth/login", {
    method: "POST",
    body: payload,
  });
}

export function requestPasswordReset(
  payload: PasswordResetRequestPayload,
): Promise<PasswordResetRequestResponse> {
  return apiRequest<PasswordResetRequestResponse>("/auth/forgot-password", {
    method: "POST",
    body: payload,
  });
}

export function confirmPasswordReset(payload: PasswordResetConfirmPayload): Promise<MessageResponse> {
  return apiRequest<MessageResponse>("/auth/reset-password", {
    method: "POST",
    body: payload,
  });
}

export function getCurrentUser(token: string): Promise<User> {
  return apiRequest<User>("/auth/me", { token });
}

export function createWorkspace(token: string, payload: WorkspaceCreatePayload): Promise<Workspace> {
  return apiRequest<Workspace>("/workspaces", {
    method: "POST",
    token,
    body: payload,
  });
}

export function getCurrentWorkspace(token: string): Promise<Workspace> {
  return apiRequest<Workspace>("/workspaces/current", { token });
}

export function updateCurrentWorkspace(
  token: string,
  payload: Partial<WorkspaceCreatePayload>,
): Promise<Workspace> {
  return apiRequest<Workspace>("/workspaces/current", {
    method: "PUT",
    token,
    body: payload,
  });
}

export function getGmailConnectUrl(token: string): Promise<GmailConnectResponse> {
  return apiRequest<GmailConnectResponse>("/gmail/connect", { token });
}

export function getGmailStatus(token: string): Promise<GmailStatus> {
  return apiRequest<GmailStatus>("/gmail/status", { token });
}

export function disconnectGmail(token: string): Promise<GmailStatus> {
  return apiRequest<GmailStatus>("/gmail/disconnect", {
    method: "DELETE",
    token,
  });
}

export function syncGmail(token: string): Promise<GmailSyncResponse> {
  return apiRequest<GmailSyncResponse>("/gmail/sync", {
    method: "POST",
    token,
    body: {
      max_results: 10,
      query: "in:inbox newer_than:30d",
    },
  });
}

export function getTickets(token: string): Promise<Ticket[]> {
  return apiRequest<Ticket[]>("/tickets", { token });
}

export function getTicket(token: string, ticketId: string): Promise<Ticket> {
  return apiRequest<Ticket>(`/tickets/${ticketId}`, { token });
}

export function updateTicketStatus(token: string, ticketId: string, status: string): Promise<Ticket> {
  return apiRequest<Ticket>(`/tickets/${ticketId}/status`, {
    method: "PUT",
    token,
    body: { status },
  });
}

export function processTicketWithAI(token: string, ticketId: string): Promise<AiProcessResponse> {
  return apiRequest<AiProcessResponse>(`/ai/process-ticket/${ticketId}`, {
    method: "POST",
    token,
  });
}

export function regenerateTicketDraft(token: string, ticketId: string): Promise<AiProcessResponse> {
  return apiRequest<AiProcessResponse>(`/ai/regenerate-draft/${ticketId}`, {
    method: "POST",
    token,
  });
}

export function getTicketDrafts(token: string, ticketId: string): Promise<AiDraft[]> {
  return apiRequest<AiDraft[]>(`/ai/tickets/${ticketId}/drafts`, { token });
}

export function sendTicketReply(token: string, ticketId: string, finalBody: string): Promise<SentReply> {
  return apiRequest<SentReply>(`/tickets/${ticketId}/send-reply`, {
    method: "POST",
    token,
    body: { final_body: finalBody },
  });
}

export function getKnowledgeDocuments(token: string): Promise<KnowledgeDocument[]> {
  return apiRequest<KnowledgeDocument[]>("/knowledge", { token });
}

export function createKnowledgeDocument(
  token: string,
  payload: { title: string; content_text: string; category?: string | null },
): Promise<KnowledgeCreateResponse> {
  return apiRequest<KnowledgeCreateResponse>("/knowledge/create", {
    method: "POST",
    token,
    body: payload,
  });
}

export function uploadKnowledgeDocument(
  token: string,
  payload: {
    file_name: string;
    content_base64: string;
    title?: string | null;
    category?: string | null;
  },
): Promise<KnowledgeCreateResponse> {
  return apiRequest<KnowledgeCreateResponse>("/knowledge/upload", {
    method: "POST",
    token,
    body: payload,
  });
}

export function searchKnowledge(
  token: string,
  payload: { query: string; limit?: number },
): Promise<KnowledgeChunk[]> {
  return apiRequest<KnowledgeChunk[]>("/knowledge/search", {
    method: "POST",
    token,
    body: payload,
  });
}

export function getAnalyticsOverview(token: string): Promise<AnalyticsOverview> {
  return apiRequest<AnalyticsOverview>("/analytics/overview", { token });
}

export function getEmailVolumeAnalytics(token: string): Promise<AnalyticsTimePoint[]> {
  return apiRequest<AnalyticsTimePoint[]>("/analytics/volume", { token });
}

export function getIntentAnalytics(token: string): Promise<AnalyticsBucket[]> {
  return apiRequest<AnalyticsBucket[]>("/analytics/intents", { token });
}

export function getSentimentAnalytics(token: string): Promise<AnalyticsBucket[]> {
  return apiRequest<AnalyticsBucket[]>("/analytics/sentiment", { token });
}

export function getStatusAnalytics(token: string): Promise<AnalyticsBucket[]> {
  return apiRequest<AnalyticsBucket[]>("/analytics/status", { token });
}

export function getUrgencyAnalytics(token: string): Promise<AnalyticsBucket[]> {
  return apiRequest<AnalyticsBucket[]>("/analytics/urgency", { token });
}

export function getResponseTimeAnalytics(token: string): Promise<ResponseTimePoint[]> {
  return apiRequest<ResponseTimePoint[]>("/analytics/response-time", { token });
}

export function getEscalationAnalytics(token: string): Promise<EscalationAnalytics> {
  return apiRequest<EscalationAnalytics>("/analytics/escalations", { token });
}

async function getErrorMessage(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: unknown; message?: unknown };
    if (typeof payload.detail === "string") {
      return payload.detail;
    }
    if (typeof payload.message === "string") {
      return payload.message;
    }
  } catch {
    // Ignore malformed error payloads and fall back to a safe generic message.
  }

  return `Request failed with status ${response.status}.`;
}
