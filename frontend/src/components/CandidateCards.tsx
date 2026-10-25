import type { ClipCandidate } from "../types"
import { CandidateCard } from "./CandidateCard"

interface Props {
  candidates: ClipCandidate[]
  videoRef: React.RefObject<HTMLVideoElement | null>
  onExport: (start: number, end: number, precise: boolean) => void
  busy: boolean
}

export function CandidateCards({ candidates, videoRef, onExport, busy }: Props) {
  if (!candidates || candidates.length === 0) {
    return (
      <div className="card">
        <span className="label">Candidates</span>
        <p className="empty">No clip candidates found. Run analysis first.</p>
      </div>
    )
  }

  return (
    <div className="card">
      <span className="label">Ranked Clip Candidates ({candidates.length})</span>
      <p className="playback-hint" style={{ marginBottom: 10 }}>
        Scores are estimates, not guarantees of virality. Click a candidate to preview,
        then export as a real clip.
      </p>
      <div className="candidate-list">
        {candidates.map((c) => (
          <CandidateCard
            key={c.id}
            candidate={c}
            videoRef={videoRef}
            onExport={onExport}
            busy={busy}
          />
        ))}
      </div>
    </div>
  )
}
