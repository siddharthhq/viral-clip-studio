export interface VideoMeta {
  id: string
  original_filename: string
  stored_path: string
  preview_url: string | null
  duration: number | null
  width: number | null
  height: number | null
  format: string | null
  size: number | null
  created_at: string
}

export interface Job {
  id: string
  video_id: string
  start: number
  end: number
  precise: boolean
  status: string
  output_path: string | null
  error: string | null
  created_at: string
  completed_at: string | null
  download_url: string | null
}

export interface TranscriptSegment {
  start: number
  end: number
  text: string
  words: unknown[]
}

export interface ClipCandidate {
  id: string
  video_id: string
  start: number
  end: number
  score: number
  hook: string | null
  context: string | null
  payoff: string | null
  strengths: string | null
  weaknesses: string | null
  evidence: string | null
  transcript_evidence: string | null
  source: string
  created_at: string
}

export interface AnalysisConfig {
  mode: string
  hosted_available: boolean
  model: string
  max_candidates: number
  min_clip_duration: number
  max_clip_duration: number
}

export interface TranscriptResult {
  video_id: string
  model: string
  language: string
  segments: TranscriptSegment[]
  created_at: string
}

export type AppView = "upload" | "editor" | "job" | "transcript" | "candidates"
