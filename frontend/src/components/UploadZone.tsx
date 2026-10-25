import { useRef, useState } from "react"
import { api } from "../services/api"
import type { VideoMeta } from "../types"

interface Props {
  onUploaded: (meta: VideoMeta) => void
  disabled: boolean
}

export function UploadZone({ onUploaded, disabled }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  const handleFiles = async (files: FileList | null) => {
    if (!files?.length) return
    try {
      const meta = await api.uploadVideo(files[0])
      onUploaded(meta)
    } catch (err) {
      alert(err instanceof Error ? err.message : "Upload failed")
    }
  }

  return (
    <div
      className={`drop-zone ${dragging ? "drag-over" : ""}`}
      onDragEnter={(e) => { e.preventDefault(); setDragging(true) }}
      onDragOver={(e) => e.preventDefault()}
      onDragLeave={(e) => { e.preventDefault(); setDragging(false) }}
      onDrop={(e) => {
        e.preventDefault()
        setDragging(false)
        handleFiles(e.dataTransfer.files)
      }}
      onClick={() => input.current?.click()}
    >
      <input
        ref={input}
        type="file"
        accept="video/*"
        disabled={disabled}
        onChange={(e) => handleFiles(e.target.files)}
      />
      {dragging ? (
        <p style={{ color: "#3b82f6", fontWeight: 600 }}>Drop video here…</p>
      ) : (
        <>
          <p>Drag &amp; drop a video, or click to browse</p>
          <p className="hint">MP4, MOV, MKV, AVI, WebM — original is preserved locally</p>
        </>
      )}
    </div>
  )
}
