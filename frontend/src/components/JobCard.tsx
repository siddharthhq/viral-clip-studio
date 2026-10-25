import { useEffect, useState } from "react"
import { api } from "../services/api"
import type { Job } from "../types"
import { formatTime } from "../lib/time"

interface Props {
  jobId: string
}

export function JobCard({ jobId }: Props) {
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [polling, setPolling] = useState(false)

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | null = null

    const load = async () => {
      try {
        const j = await api.getJob(jobId)
        setJob(j)
        if (j.status === "queued" || j.status === "processing") {
          setPolling(true)
          timer = setTimeout(load, 500)
        } else {
          setPolling(false)
          if (j.status === "failed") {
            setError(j.error ?? "Export failed")
          }
        }
      } catch (err) {
        setPolling(false)
        setError(err instanceof Error ? err.message : "Failed to load job status")
      }
    }

    load()
    return () => {
      if (timer) clearTimeout(timer)
    }
  }, [jobId])

  if (!job) {
    return (
      <div className="card">
        <span className="label">Export job</span>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span className="spinner" /> Preparing export…
        </div>
      </div>
    )
  }

  const statusLabel =
    job.status === "completed"
      ? "Completed"
      : job.status.charAt(0).toUpperCase() + job.status.slice(1)

  const isCompleted = job.status === "completed"
  const downloadUrl = isCompleted && job.download_url ? api.exportUrl(job.download_url) : null

  return (
    <div className="card">
      <span className="label">Export job</span>
      <div className="input-row" style={{ gap: 10 }}>
        <span className={`status-chip ${isCompleted ? "ok" : job.status === "failed" ? "bad" : ""}`}>
          {statusLabel}
        </span>
        {isCompleted && downloadUrl && (
          <a
            href={downloadUrl}
            download
            className="btn-primary"
          >
            Download MP4
          </a>
        )}
        {job.status === "failed" && (
          <button className="btn-danger">Dismiss</button>
        )}
        {polling && <span className="spinner" style={{ transform: "scale(0.7)" }} />}
      </div>
      {isCompleted && job.start != null && job.end != null && (
        <p style={{ fontSize: "0.8rem", color: "#a1a1aa", marginTop: 8 }}>
          Range {formatTime(job.start)} → {formatTime(job.end)}
          {job.precise ? " • precise (re-encoded)" : ""}
        </p>
      )}
      {(error || (job.error && job.status !== "completed")) && (
        <div className="error-box">{error || job.error}</div>
      )}
    </div>
  )
}
