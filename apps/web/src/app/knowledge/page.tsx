"use client";

import { FileText, RefreshCcw, Search, Upload } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import {
  ApiError,
  createKnowledgeDocument,
  getKnowledgeDocuments,
  searchKnowledge,
  type KnowledgeChunk,
  type KnowledgeDocument,
  uploadKnowledgeDocument,
} from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

export default function KnowledgePage() {
  const router = useRouter();
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [searchResults, setSearchResults] = useState<KnowledgeChunk[]>([]);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("faq");
  const [contentText, setContentText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [query, setQuery] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isSearching, setIsSearching] = useState(false);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getKnowledgeDocuments(token)
      .then(setDocuments)
      .catch(() => {
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [router]);

  async function refreshDocuments(token: string) {
    setDocuments(await getKnowledgeDocuments(token));
  }

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    setError(null);
    setMessage(null);
    setIsSaving(true);
    try {
      const result = await createKnowledgeDocument(token, {
        title,
        category,
        content_text: contentText,
      });
      setTitle("");
      setContentText("");
      setMessage(`Knowledge saved and indexed into ${result.chunk_count} chunk(s).`);
      await refreshDocuments(token);
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSaving(false);
    }
  }

  async function handleUpload() {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    if (!selectedFile) {
      setError("Choose a file first.");
      return;
    }

    setError(null);
    setMessage(null);
    setIsUploading(true);
    try {
      const result = await uploadKnowledgeDocument(token, {
        file_name: selectedFile.name,
        content_base64: await readFileAsDataUrl(selectedFile),
        title: title.trim() || null,
        category: category.trim() || null,
      });
      setTitle("");
      setSelectedFile(null);
      setMessage(`${result.document.title} uploaded and indexed into ${result.chunk_count} chunk(s).`);
      await refreshDocuments(token);
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsUploading(false);
    }
  }

  async function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    setError(null);
    setMessage(null);
    setIsSearching(true);
    try {
      setSearchResults(await searchKnowledge(token, { query, limit: 5 }));
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSearching(false);
    }
  }

  return (
    <main className="mx-auto min-h-screen max-w-7xl px-6 py-8 sm:px-10 lg:px-12">
      <nav className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <Link className="flex items-center gap-3 font-semibold tracking-tight" href="/dashboard">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--brand)] text-white">G</span>
          Gmail Support Agent
        </Link>
        <Link
          className="rounded-xl border border-[var(--border)] bg-white px-4 py-2.5 text-sm font-semibold shadow-sm"
          href="/dashboard"
        >
          Back to dashboard
        </Link>
      </nav>

      <section className="py-10">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Knowledge base</p>
        <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em] sm:text-5xl">
          Add company knowledge for grounded AI replies.
        </h1>
        <p className="mt-5 max-w-2xl leading-7 text-[var(--muted)]">
          Paste FAQs, refund rules, shipping policies, warranty notes, or support procedures. The backend chunks the
          content, embeds it with Gemini, and stores it in PostgreSQL pgvector.
        </p>
      </section>

      {message ? (
        <section className="mb-6 rounded-2xl border border-blue-100 bg-blue-50 p-5 text-sm text-[var(--brand)]">
          {message}
        </section>
      ) : null}
      {error ? <section className="mb-6 rounded-2xl bg-red-50 p-5 text-sm text-red-700">{error}</section> : null}

      <section className="grid gap-6 lg:grid-cols-[1fr_24rem]">
        <form className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm" onSubmit={handleCreate}>
          <h2 className="flex items-center gap-2 text-xl font-semibold">
            <FileText size={20} aria-hidden="true" />
            Create knowledge document
          </h2>
          <p className="mt-2 text-sm leading-6 text-[var(--muted)]">
            Paste text directly, or upload a local TXT, Markdown, CSV, DOCX, or text-based PDF file.
          </p>
          <div className="mt-6 grid gap-4">
            <label className="grid gap-2 text-sm font-medium" htmlFor="knowledge-title">
              Title
              <input
                className="rounded-xl border border-[var(--border)] px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
                id="knowledge-title"
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Refund policy"
                required
                value={title}
              />
            </label>
            <label className="grid gap-2 text-sm font-medium" htmlFor="knowledge-category">
              Category
              <input
                className="rounded-xl border border-[var(--border)] px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
                id="knowledge-category"
                onChange={(event) => setCategory(event.target.value)}
                placeholder="faq, shipping, refund..."
                value={category}
              />
            </label>
            <label className="grid gap-2 text-sm font-medium" htmlFor="knowledge-content">
              Content for pasted document
              <textarea
                className="min-h-80 rounded-2xl border border-[var(--border)] px-4 py-3 font-normal leading-7 outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
                id="knowledge-content"
                minLength={20}
                onChange={(event) => setContentText(event.target.value)}
                placeholder="Paste company FAQ, policy, or support instructions here..."
                required
                value={contentText}
              />
            </label>
          </div>

          <div className="mt-5 rounded-2xl border border-dashed border-[var(--border)] bg-slate-50 p-4">
            <label className="grid gap-2 text-sm font-medium" htmlFor="knowledge-file">
              Upload local file
              <input
                accept=".txt,.md,.markdown,.csv,.docx,.pdf"
                className="rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-normal outline-none file:mr-4 file:rounded-lg file:border-0 file:bg-blue-50 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-[var(--brand)]"
                id="knowledge-file"
                onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
                type="file"
              />
            </label>
            <p className="mt-2 text-xs leading-5 text-[var(--muted)]">
              Local max size: 5 MB. PDF extraction is best-effort for text-based PDFs.
            </p>
          </div>

          <div className="mt-5 flex flex-wrap gap-3">
            <button
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--brand)] px-5 py-3 font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={isSaving}
              type="submit"
            >
              <RefreshCcw className={isSaving ? "animate-spin" : ""} size={18} aria-hidden="true" />
              {isSaving ? "Indexing..." : "Save pasted text"}
            </button>
            <button
              className="inline-flex items-center gap-2 rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white shadow-lg shadow-slate-950/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={isUploading || !selectedFile}
              onClick={handleUpload}
              type="button"
            >
              <Upload className={isUploading ? "animate-pulse" : ""} size={18} aria-hidden="true" />
              {isUploading ? "Uploading..." : "Upload and index file"}
            </button>
          </div>
        </form>

        <aside className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h2 className="text-xl font-semibold">Indexed documents</h2>
          {isLoading ? (
            <p className="mt-4 text-sm text-[var(--muted)]">Loading documents...</p>
          ) : documents.length === 0 ? (
            <p className="mt-4 text-sm leading-6 text-[var(--muted)]">
              No knowledge documents yet. Add one to start grounding Gemini replies.
            </p>
          ) : (
            <div className="mt-4 grid gap-3">
              {documents.map((document) => (
                <article key={document.id} className="rounded-2xl border border-[var(--border)] bg-slate-50 p-4">
                  <h3 className="font-semibold">{document.title}</h3>
                  <p className="mt-1 text-xs uppercase tracking-wide text-[var(--muted)]">
                    {document.category ?? "uncategorized"} · {document.chunk_count} chunk(s)
                  </p>
                </article>
              ))}
            </div>
          )}
        </aside>
      </section>

      <section className="mt-6 rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">
        <form className="flex flex-col gap-3 sm:flex-row" onSubmit={handleSearch}>
          <input
            className="min-h-12 flex-1 rounded-xl border border-[var(--border)] px-4 py-3 outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search your knowledge base..."
            required
            value={query}
          />
          <button
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white shadow-lg shadow-slate-950/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={isSearching}
            type="submit"
          >
            <Search size={18} aria-hidden="true" />
            {isSearching ? "Searching..." : "Search"}
          </button>
        </form>

        {searchResults.length > 0 ? (
          <div className="mt-5 grid gap-4">
            {searchResults.map((result) => (
              <article key={result.id} className="rounded-2xl border border-[var(--border)] bg-slate-50 p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <h3 className="font-semibold">{result.document_title}</h3>
                  <span className="text-xs font-semibold uppercase tracking-wide text-[var(--muted)]">
                    {Math.round(result.similarity * 100)}% match
                  </span>
                </div>
                <p className="mt-3 line-clamp-4 text-sm leading-6 text-[var(--muted)]">{result.chunk_text}</p>
              </article>
            ))}
          </div>
        ) : null}
      </section>
    </main>
  );
}

function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.addEventListener("load", () => {
      if (typeof reader.result === "string") {
        resolve(reader.result);
      } else {
        reject(new Error("Could not read file as base64."));
      }
    });
    reader.addEventListener("error", () => reject(reader.error ?? new Error("Could not read file.")));
    reader.readAsDataURL(file);
  });
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Knowledge base action failed. Please check the backend and try again.";
}
