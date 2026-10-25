import { useCallback, useState } from "react"
import type { VideoMeta } from "../types"
import { formatTime, secondsToMMSS, validateRange, parseTimeHMS } from "../lib/time"
import { TimelineRange } from "./TimelineRange"

interface Props {
  video: VideoMeta
  videoRef: React.RefObject<HTMLVideoElement | null>
  onCreate: (start: number, end: number, precise: boolean) => void
  disabled: boolean
}

const MIN_DURATION = 0.5

export function ClipEditor({ video, videoRef, onCreate, disabled }: Props) {
  const duration = video.duration ?? 0
  const [startSec, setStartSec] = useState(0)
  const [endSec, setEndSec] = useState(() => Math.min(duration, duration))
  const [startStr, setStartStr] = useState(secondsToMMSS(0))
  const [endStr, setEndStr] = useState(() => secondsToMMSS(duration))
  const [precise, setPrecise] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const validation = validateRange(startSec, endSec, duration, MIN_DURATION)
  const canCut = !disabled && !busy && validation.valid && duration > 0
  const selectedDuration = endSec - startSec

  // Sync text inputs <-> numeric state
  const onStartInput = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setStartStr(e.target.value)
      const parsed = parseTimeHMS(e.target.value)
      if (parsed !== null) setStartSec(parsed)
    },
    []
  )

  const onEndInput = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setEndStr(e.target.value)
      const parsed = parseTimeHMS(e.target.value)
      if (parsed !== null) setEndSec(parsed)
    },
    []
  )

  const onStartBlur = useCallback(() => {
    setStartStr(secondsToMMSS(startSec))
  }, [startSec])

  const onEndBlur = useCallback(() => {
    setEndStr(secondsToMMSS(endSec))
  }, [endSec])

  const onTimelineChange = useCallback((s: number, e: number) => {
    setStartSec(s)
    setEndSec(e)
    setStartStr(secondsToMMSS(s))
    setEndStr(secondsToMMSS(e))
  }, [])

  const setStartFromPlayback = useCallback(() => {
    const t = videoRef.current?.currentTime
    if (t == null) return
    const newStart = Math.min(t, endSec - MIN_DURATION)
    setStartSec(newStart)
    setStartStr(secondsToMMSS(newStart))
  }, [endSec, videoRef])

  const setEndFromPlayback = useCallback(() => {
    const t = videoRef.current?.currentTime
    if (t == null) return
    const newEnd = Math.max(t, startSec + MIN_DURATION)
    setEndSec(newEnd)
    setEndStr(secondsToMMSS(newEnd))
  }, [startSec, videoRef])

  const handleCreate = useCallback(async (e: React.FormEvent) => {
    e.preventDefault()
    if (!validation.valid) {
      setError(validation.error ?? "Invalid selection")
      return
    }
    setError(null)
    setBusy(true)
    try {
      await onCreate(startSec, endSec, precise)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create export job")
    } finally {
      setBusy(false)
    }
  }, [startSec, endSec, precise, validation, onCreate])

  const invalidReason = validation.error ?? (busy ? "Export in progress" : null)

  return (
    <form className="card clip-editor" onSubmit={handleCreate}>
      <span className="label">Select clip section</span>

      <TimelineRange
        video={video}
        start={startSec}
        end={endSec}
        onChange={onTimelineChange}
        disabled={disabled || busy}
      />

      <div className="input-row">
        <div style={{ flex: 1 }}>
          <label className="label" style={{ display: "block", marginBottom: 4 }}>
            Start time
          </label>
          <input
            type="text"
            value={startStr}
            onChange={onStartInput}
            onBlur={onStartBlur}
            placeholder="0:00"
            disabled={disabled || busy}
            spellCheck={false}
          />
          <div className="time-hint">
            {formatTime(startSec)} / {formatTime(duration)}
          </div>
        </div>
        <div style={{ flex: 1 }}>
          <label className="label" style={{ display: "block", marginBottom: 4 }}>
            End time
          </label>
          <input
            type="text"
            value={endStr}
            onChange={onEndInput}
            onBlur={onEndBlur}
            placeholder={`0:00`}
            disabled={disabled || busy}
            spellCheck={false}
          />
          <div className="time-hint">
            {formatTime(endSec)} / {formatTime(duration)}
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 8, justifyContent: "flex-end" }}>
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={precise}
              onChange={(e) => setPrecise(e.target.checked)}
              disabled={disabled || busy}
            />
            Precise cut (re-encode, frame-accurate)
          </label>
          <p className="mode-hint">
            {precise
              ? "Slower, but output matches selection exactly"
              : "Faster stream copy; cut snaps to nearest keyframe"}
          </p>
        </div>
      </div>

      <div className="selected-summary">
        <span className="summary-item"><strong>Selected:</strong> {secondsToMMSS(selectedDuration)}</span>
        <span className="summary-item"><strong>Range:</strong> {secondsToMMSS(startSec)} → {secondsToMMSS(endSec)}</span>
      </div>

      <div className="playback-controls">
        <button
          type="button"
          className="btn-outline"
          onClick={setStartFromPlayback}
          disabled={disabled || busy || !videoRef.current}
          title="Set start time to video's current playback position"
        >
          Set start at playhead
        </button>
        <button
          type="button"
          className="btn-outline"
          onClick={setEndFromPlayback}
          disabled={disabled || busy || !videoRef.current}
          title="Set end time to video's current playback position"
        >
          Set end at playhead
        </button>
        <p className="playback-hint">
          Pause the video at the desired frame, then click "Set start" or "Set end".
        </p>
      </div>

      <button
        type="submit"
        className={`btn-primary ${!canCut ? "disabled" : ""}`}
        disabled={!canCut}
      >
        {busy ? "Exporting…" : "Cut clip"}
      </button>

      {invalidReason && !busy && (
        <div className="error-box">{invalidReason}</div>
      )}
      {error && (
        <div className="error-box">{error}</div>
      )}
    </form>
  )
}
