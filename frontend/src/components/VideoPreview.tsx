import type { VideoMeta } from "../types"
import { api } from "../services/api"
import { formatTime } from "../lib/time"

interface Props {
  video: VideoMeta
  videoRef?: React.LegacyRef<HTMLVideoElement>
}

export function VideoPreview({ video, videoRef }: Props) {
  const durationSec = video.duration ?? 0
  const fileName = video.stored_path.split("/").pop() ?? video.original_filename

  return (
    <div className="card">
      <video
        ref={videoRef ?? undefined}
        className="video-player"
        src={api.previewUrl(video.stored_path)}
        controls
        poster=""
      />
      <div className="meta-grid">
        <div className="meta-item">
          <span className="label">Duration</span>
          <div className="value">{formatTime(durationSec)}</div>
        </div>
        <div className="meta-item">
          <span className="label">Resolution</span>
          <div className="value">
            {video.width && video.height
              ? `${video.width} × ${video.height}`
              : "--"}
          </div>
        </div>
        <div className="meta-item">
          <span className="label">Format</span>
          <div className="value muted">{video.format ?? "--"}</div>
        </div>
        <div className="meta-item">
          <span className="label">Size</span>
          <div className="value muted">
            {(video.size ?? 0) > 0
              ? `${((video.size ?? 0) / 1024 / 1024).toFixed(2)} MB`
              : "--"}
          </div>
        </div>
      </div>
      <p style={{ fontSize: "0.8rem", color: "#a1a1aa", marginTop: 8 }}>
        Source: {fileName}
      </p>
    </div>
  )
}
