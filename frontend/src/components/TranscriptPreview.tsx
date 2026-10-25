import type { TranscriptSegment, VideoMeta } from "../types"
import { formatTime, secondsToMMSS } from "../lib/time"

interface Props {
  video: VideoMeta
  segments: TranscriptSegment[]
  onSelectSegment: (start: number, end: number) => void
}

export function TranscriptPreview({ video, segments, onSelectSegment }: Props) {
  const duration = video.duration ?? 0

  if (!segments || segments.length === 0) {
    return (
      <div className="card">
        <span className="label">Transcript</span>
        <p className="empty">No transcript available. Run transcription first.</p>
      </div>
    )
  }

  return (
    <div className="card">
      <div className="timeline-label-row">
        <span className="label">Transcript ({segments.length} segments)</span>
        <span className="timeline-info">
          {secondsToMMSS(0)} → {formatTime(duration)}
        </span>
      </div>
      <div className="transcript-list">
        {segments.map((seg, i) => (
          <div
            key={i}
            className={`transcript-segment ${i % 2 === 0 ? "segment-even" : "segment-odd"}`}
            onClick={() => onSelectSegment(seg.start, seg.end)}
          >
            <span className="segment-time">{formatTime(seg.start)}</span>
            <span className="segment-text">{seg.text}</span>
          </div>
        ))}
      </div>
      <p className="playback-hint">
        Click a segment to set it as your clip range. Transcript is cached locally;
        re-uploading the same video reuses the cached result.
      </p>
    </div>
  )
}
