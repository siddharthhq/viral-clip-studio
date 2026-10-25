/// <reference types="vite/client" />

import type { VideoMeta, Job } from "../types"
import type { TranscriptResult, ClipCandidate, AnalysisConfig } from "../types"

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(
  /\/+$/,
  "",
)

function extractErrorDetail(body: unknown): string {
  const raw = (body as { detail?: unknown } | null)?.detail
  if (typeof raw === "string") return raw
  if (Array.isArray(raw)) {
    return raw
      .map((e: unknown) => {
        if (e && typeof e === "object" && "msg" in e) return String((e as { msg?: unknown }).msg)
        return String(e)
      })
      .join(", ")
  }
  if (raw && typeof raw === "object") return String(raw)
  return ""
}

async function json<T>(input: RequestInfo | URL, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${input}`, init)
  if (!res.ok) {
    let detail = ""
    try {
      const body = await res.json()
      detail = extractErrorDetail(body) || res.statusText
    } catch {
      detail = res.statusText
    }
    throw new Error(detail || `Request failed (${res.status})`)
  }
  return (await res.json()) as T
}

export const api = {
  health: () => json<{ status: string; ffmpeg: boolean; ffprobe: boolean }>("/health"),
  uploadVideo: (file: File) => {
    const form = new FormData()
    form.append("file", file)
    return json<VideoMeta>("/api/videos", { method: "POST", body: form })
  },
  getVideo: (id: string) => json<VideoMeta>(`/api/videos/${id}`),
  createJob: (body: {
    video_id: string
    start: number
    end: number
    precise?: boolean
  }) => json<Job>("/api/jobs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }),
  getJob: (id: string) => json<Job>(`/api/jobs/${id}`),
  exportUrl: (filename: string) => `${BASE_URL}/api/exports/${filename}`,
  previewUrl: (path: string) => `${BASE_URL}/api/uploads/${path.split("/").pop()}`,

  // Transcription
  transcribeVideo: (body: {
    video_id: string
    language?: string
    threads?: number
  }) => json<{ job_id: string; status: string }>(
    `/api/transcription/${body.video_id}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ language: body.language, threads: body.threads }),
    }
  ),
  getTranscript: (video_id: string) => json<TranscriptResult>(
    `/api/transcription/transcript/${video_id}`
  ),
  transcriptionStatus: (job_id: string) => json<{
    job_id: string
    status: string
    progress: number
    error: string | null
    result: unknown
  }>(`/api/transcription/status/${job_id}`),

  // Analysis
  getAnalysisConfig: () => json<AnalysisConfig>("/api/analysis/config"),
  analyzeVideo: (body: {
    video_id: string
    mode?: string
    max_candidates?: number
  }) => json<{
    job_id: string
    status: string
    mode_used: string
    hosted_available: boolean
  }>(
    `/api/analysis/${body.video_id}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: body.mode, max_candidates: body.max_candidates }),
    }
  ),
  getCandidates: (video_id: string) => json<ClipCandidate[]>(
    `/api/analysis/candidates/${video_id}`
  ),
  analysisStatus: (job_id: string) => json<{
    job_id: string
    status: string
    progress: number
    error: string | null
    result: unknown
  }>(`/api/analysis/status/${job_id}`),
}
