import { useRef, useState } from "react"
import type {
  AppView,
  ClipCandidate,
  TranscriptResult,
  VideoMeta,
} from "./types"
import { api } from "./services/api"
import { UploadZone } from "./components/UploadZone"
import { VideoPreview } from "./components/VideoPreview"
import { ClipEditor } from "./components/ClipEditor"
import { JobCard } from "./components/JobCard"
import { TranscriptPreview } from "./components/TranscriptPreview"
import { AnalysisControls } from "./components/AnalysisControls"
import { CandidateCards } from "./components/CandidateCards"

export default function App() {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const [view, setView] = useState<AppView>("upload")
  const [video, setVideo] = useState<VideoMeta | null>(null)
  const [job, setJob] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null)
  const [transcript, setTranscript] = useState<TranscriptResult | null>(null)
  const [candidates, setCandidates] = useState<ClipCandidate[]>([])
  

  const handleUploaded = async (meta: VideoMeta) => {
    setBusy(true)
    try {
      const full = await api.getVideo(meta.id)
      setVideo(full)
      setView("editor")
      setJob(null)
      setDownloadUrl(null)
      setTranscript(null)
      setCandidates([])
    } finally {
      setBusy(false)
    }
  }

  const handleCut = async (start: number, end: number, precise: boolean) => {
    setBusy(true)
    try {
      const created = await api.createJob({ video_id: video!.id, start, end, precise })
      setJob(created.id)
      setView("job")
    } catch (err) {
      throw err
    } finally {
      setBusy(false)
    }
  }





  const seekTo = (start: number) => {
    const el = videoRef.current
    if (el) el.currentTime = start
  }

  return (
    <div className="container">
      <header>
        <div className="app-title">Viral Clip <span className="accent">Studio</span></div>
        {busy && (
          <span className="status-chip bad" style={{ marginLeft: "auto" }}>
            <span className="spinner" style={{ transform: "scale(0.75)", marginRight: 6 }} />
            Working…
          </span>
        )}
        {!busy && (
          <span className="status-chip ok">local backend</span>
        )}
      </header>

      {view === "upload" && (
        <>
          <UploadZone onUploaded={handleUploaded} disabled={busy} />
          <p style={{ color: "#a1a1aa", fontSize: "0.85rem", marginTop: 10 }}>
            Upload a video to begin. The original file is preserved locally; only
            the cut clip is exported.
          </p>
        </>
      )}

      {view === "editor" && video && (
        <>
          <VideoPreview video={video} videoRef={videoRef} />
          <ClipEditor
            video={video}
            videoRef={videoRef}
            onCreate={handleCut}
            disabled={busy}
          />
          <AnalysisControls
            video={video}
            hasTranscript={!!transcript}
            disabled={busy}
          />
        </>
      )}

      {view === "transcript" && video && transcript && (
        <>
          <VideoPreview video={video} videoRef={videoRef} />
          <div style={{ display: "flex", gap: 16, marginBottom: 16 }}>
            <button
              type="button"
              className="btn-outline"
              onClick={() => setView("editor")}
            >
              Back to editor
            </button>
            <button
              type="button"
              className="btn-primary"
              onClick={() => {
                setView("candidates")
              }}
              disabled={!candidates || candidates.length === 0}
            >
              View candidates
            </button>
          </div>
          <TranscriptPreview
            video={video}
            segments={transcript.segments}
            onSelectSegment={(start) => {
              setView("editor")
              seekTo(start)
            }}
          />
        </>
      )}

      {view === "candidates" && video && (
        <>
          <VideoPreview video={video} videoRef={videoRef} />
          <div style={{ display: "flex", gap: 16, marginBottom: 16 }}>
            <button
              type="button"
              className="btn-outline"
              onClick={() => setView("editor")}
            >
              Back to editor
            </button>
          </div>
          <CandidateCards
            candidates={candidates}
            videoRef={videoRef}
            onExport={(start, end, precise) => {
              handleCut(start, end, precise)
            }}
            busy={busy}
          />
        </>
      )}

      {view === "job" && video && job && (
        <>
          <VideoPreview video={video} videoRef={videoRef} />
          <JobCard jobId={job} />
          {downloadUrl && (
            <p style={{ color: "#a1a1aa", fontSize: "0.85rem", marginTop: 10 }}>
              Download link ready above.
            </p>
          )}
        </>
      )}
    </div>
  )
}
