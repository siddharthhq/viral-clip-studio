import type { ClipCandidate } from "../types"
import { formatTime, secondsToMMSS } from "../lib/time"

interface Props {
  candidate: ClipCandidate
  videoRef: React.RefObject<HTMLVideoElement | null>
  onExport: (start: number, end: number, precise: boolean) => void
  busy: boolean
}

export function CandidateCard({ candidate, videoRef, onExport, busy }: Props) {
  const start = candidate.start
  const end = candidate.end
  const clipDuration = end - start
  const scorePct = Math.min(Math.max(candidate.score, 0), 100)

  const setPlayhead = () => {
    const el = videoRef.current
    if (el) el.currentTime = start
  }

  const handleExport = (precise: boolean) => {
    onExport(start, end, precise)
  }

  return (
    <div className="card candidate-card">
      <div className="timeline-label-row">
        <span className="label">Candidate #{candidate.id.slice(0, 4)}</span>
        <span className="timeline-info">
          Score: {candidate.score} ({secondsToMMSS(start)} → {secondsToMMSS(end)}, {secondsToMMSS(clipDuration)})
        </span>
      </div>

      <div className="transcript-list">
        <div className="transcript-segment">
          <span className="segment-time">{formatTime(start)}</span>
          <span className="segment-text">
            <strong>Hook:</strong> {candidate.hook ?? "—"}
          </span>
        </div>
        {candidate.context && (
          <div className="transcript-segment segment-odd">
            <span className="segment-time">Context</span>
            <span className="segment-text">{candidate.context}</span>
          </div>
        )}
        {candidate.payoff && (
          <div className="transcript-segment">
            <span className="segment-time">Payoff</span>
            <span className="segment-text">{candidate.payoff}</span>
          </div>
        )}
      </div>

      <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
        <button
          type="button"
          className="btn-outline"
          onClick={setPlayhead}
          disabled={busy || !videoRef.current}
          title="Seek preview to clip start"
        >
          Preview at start
        </button>
        <button
          type="button"
          className="btn-outline"
          onClick={() => handleExport(false)}
          disabled={busy}
        >
          Export (stream copy)
        </button>
        <button
          type="button"
          className="btn-outline"
          onClick={() => handleExport(true)}
          disabled={busy}
        >
          Export (precise)
        </button>
      </div>

      <div style={{ marginTop: 8, display: "flex", gap: 10, alignItems: "center" }}>
        <div style={{ flex: 1, height: 6, background: "#27272a", borderRadius: 3, overflow: "hidden" }}>
          <div
            style={{
              width: `${scorePct}%`,
              height: "100%",
              background: scorePct > 70 ? "#4ade80" : scorePct > 40 ? "#fbbf24" : "#f87171",
            }}
          />
        </div>
        <span style={{ fontSize: "0.75rem", color: "#a1a1aa", whiteSpace: "nowrap" }}>
          {candidate.score} — {candidate.source}
        </span>
      </div>

      {candidate.strengths && (
        <p className="playback-hint" style={{ marginTop: 6 }}>
          <strong>Strengths:</strong> {candidate.strengths}
        </p>
      )}
      {candidate.weaknesses && (
        <p className="playback-hint" style={{ marginTop: 4, color: "#f87171" }}>
          <strong>Weaknesses:</strong> {candidate.weaknesses}
        </p>
      )}
      <p className="playback-hint" style={{ marginTop: 6 }}>
        <em>Score is an estimate, not a guarantee of virality.</em>
      </p>
    </div>
  )
}
