import { useEffect, useState } from "react"
import type { AnalysisConfig, VideoMeta } from "../types"
import { api } from "../services/api"

interface Props {
  video: VideoMeta
  hasTranscript: boolean
  disabled: boolean
}

export function AnalysisControls({ video, hasTranscript, disabled }: Props) {
  const [config, setConfig] = useState<AnalysisConfig | null>(null)
  const [mode, setMode] = useState("local")
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [progress, setProgress] = useState(0)
  const [statusText, setStatusText] = useState("")

  useEffect(() => {
    api.getAnalysisConfig()
      .then((c) => {
        setConfig(c)
        setMode("local")
      })
      .catch(() => setConfig(null))
  }, [])

  const handleAnalyze = async () => {
    if (!video.duration) return
    setBusy(true)
    setError(null)
    setProgress(0)
    setStatusText("Starting analysis…")
    try {
      const created = await api.analyzeVideo({
        video_id: video.id,
        mode,
        max_candidates: config?.max_candidates ?? 8,
      })
      // Poll for completion.
      await pollAnalysis(created.job_id)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed")
    } finally {
      setBusy(false)
    }
  }

  const pollAnalysis = async (jobId: string) => {
    for (let i = 0; i < 120; i++) {
      await new Promise((r) => setTimeout(r, 500))
      try {
        const st = await api.analysisStatus(jobId)
        setProgress(st.progress)
        setStatusText(st.status)
        if (st.status === "completed") {
          const result = st.result as { candidates?: unknown[]; mode_used?: string; error?: string } | null
          if (result?.error) setError(result.error)
          if (result?.mode_used) setMode(result.mode_used)
          return
        }
        if (st.status === "failed") {
          setError(st.error ?? "Analysis failed")
          return
        }
      } catch {
        // Keep polling.
      }
    }
    setError("Analysis timed out")
  }

  const canAnalyze = hasTranscript && !busy && video.duration && video.duration > 0
  const modeLabel = mode === "hosted" && config?.hosted_available
    ? "Hosted (OpenRouter)"
    : "Local heuristic"

  return (
    <div className="card">
      <span className="label">AI Clip Discovery</span>
      {!config && (
        <p className="empty">Loading analysis configuration…</p>
      )}
      {config && (
        <>
          {!hasTranscript && (
            <div className="error-box">
              Transcribe the video first, then run clip discovery.
            </div>
          )}
          <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 10 }}>
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={mode === "hosted" && config.hosted_available}
                onChange={(e) => setMode(e.target.checked ? "hosted" : "local")}
                disabled={disabled || !config.hosted_available || !hasTranscript || busy}
              />
              Enable hosted analysis (OpenRouter)
            </label>
            <span className="mode-hint">
              {config.hosted_available
                ? `Model: {config.model}`
                : "Not configured — set VCS_OPENROUTER_API_KEY"}
            </span>
          </div>
          <p className="mode-hint">
            {mode === "hosted"
              ? "Sends transcript text only (not video/audio) to your configured OpenRouter endpoint."
              : "Local heuristic scoring — no API key, no data leaves your Mac."}
          </p>
          <button
            type="button"
            className={`btn-primary ${!canAnalyze ? "disabled" : ""}`}
            disabled={!canAnalyze}
            onClick={handleAnalyze}
          >
            {busy ? `Analyzing… ${progress}%` : `Find clips (${modeLabel})`}
          </button>
          {statusText && (
            <p className="playback-hint">{statusText}</p>
          )}
          {error && <div className="error-box">{error}</div>}
        </>
      )}
    </div>
  )
}
