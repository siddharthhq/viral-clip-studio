import { useCallback, useRef, useState } from "react"
import { formatTime, percentOf, clamp, secondsToMMSS } from "../lib/time"
import type { VideoMeta } from "../types"

interface Props {
  video: VideoMeta
  start: number
  end: number
  onChange: (start: number, end: number) => void
  disabled?: boolean
}

const MIN_DURATION = 0.5 // seconds

export function TimelineRange({ video, start, end, onChange, disabled = false }: Props) {
  const duration = video.duration ?? 0
  const trackRef = useRef<HTMLDivElement>(null)
  const [dragging, setDragging] = useState<"start" | "end" | null>(null)

  // Convert seconds -> percent of track width
  const startPct = percentOf(start, duration)
  const endPct = percentOf(end, duration)
  const selectedPct = endPct - startPct
  const selectedDuration = end - start

  const getClientX = (e: React.MouseEvent | React.TouchEvent): number => {
    if ("touches" in e) return e.touches[0].clientX
    return e.clientX
  }

  const handleMove = useCallback(
    (handle: "start" | "end", clientX: number) => {
      if (!trackRef.current) return
      const rect = trackRef.current.getBoundingClientRect()
      const x = clamp(clientX - rect.left, 0, rect.width)
      let pct = (x / rect.width) * 100
      // Snap to 0.1s increments for fine control
      const seconds = (pct / 100) * duration
      const snapped = Math.round(seconds * 10) / 10

      if (handle === "start") {
        const newStart = clamp(snapped, 0, end - MIN_DURATION)
        const newEnd = clamp(end, newStart + MIN_DURATION, duration)
        onChange(newStart, newEnd)
      } else {
        const newEnd = clamp(snapped, start + MIN_DURATION, duration)
        const newStart = clamp(start, 0, newEnd - MIN_DURATION)
        onChange(newStart, newEnd)
      }
    },
    [duration, start, end, MIN_DURATION, onChange]
  )

  const onMouseDown = useCallback(
    (handle: "start" | "end") => (e: React.MouseEvent<HTMLButtonElement>) => {
      e.preventDefault()
      setDragging(handle)
    },
    []
  )

  const onTouchStart = useCallback(
    (handle: "start" | "end") => (e: React.TouchEvent<HTMLButtonElement>) => {
      e.preventDefault()
      setDragging(handle)
    },
    []
  )

  const onMouseMove = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      if (!dragging) return
      handleMove(dragging, e.clientX)
    },
    [dragging, handleMove]
  )

  const onTouchMove = useCallback(
    (e: React.TouchEvent<HTMLDivElement>) => {
      if (!dragging) return
      handleMove(dragging, getClientX(e))
    },
    [dragging, handleMove]
  )

  const onMouseUp = useCallback(() => setDragging(null), [])
  const onTouchEnd = useCallback(() => setDragging(null), [])

  const handleKeyDown = useCallback(
    (handle: "start" | "end") => (e: React.KeyboardEvent) => {
      if (disabled) return
      const step = 0.1
      if (e.key === "ArrowLeft") {
        e.preventDefault()
        const delta = handle === "start" ? -step : -step
        if (handle === "start") {
          onChange(clamp(start + delta, 0, end - MIN_DURATION), end)
        } else {
          onChange(start, clamp(end + delta, start + MIN_DURATION, duration))
        }
      } else if (e.key === "ArrowRight") {
        e.preventDefault()
        const delta = handle === "start" ? step : step
        if (handle === "start") {
          onChange(clamp(start + delta, 0, end - MIN_DURATION), end)
        } else {
          onChange(start, clamp(end + delta, start + MIN_DURATION, duration))
        }
      }
    },
    [disabled, start, end, duration, MIN_DURATION, onChange]
  )

  const isValid = end > start && end - start >= MIN_DURATION && end <= duration

  return (
    <div className="timeline-card" onMouseMove={onMouseMove} onTouchMove={onTouchMove}
         onMouseUp={onMouseUp} onTouchEnd={onTouchEnd}>
      <div className="timeline-label-row">
        <span className="label">Timeline</span>
        <span className="timeline-info">
          {secondsToMMSS(start)} → {secondsToMMSS(end)} (selected {secondsToMMSS(selectedDuration)})
        </span>
      </div>

      <div className="timeline-track" ref={trackRef} role="slider"
           aria-valuemin={0} aria-valuemax={duration}
           aria-valuenow={start} aria-label="Clip start">
        <div className="timeline-fill"
             style={{ left: `${startPct}%`, width: `${selectedPct}%` }} />
        <button
          type="button"
          className={`timeline-handle timeline-handle-start ${dragging === "start" ? "active" : ""} ${disabled ? "disabled" : ""}`}
          style={{ left: `${startPct}%` }}
          onMouseDown={onMouseDown("start")}
          onTouchStart={onTouchStart("start")}
          onKeyDown={handleKeyDown("start")}
          tabIndex={disabled ? -1 : 0}
          aria-label="Start handle"
          disabled={disabled}
        />
        <button
          type="button"
          className={`timeline-handle timeline-handle-end ${dragging === "end" ? "active" : ""} ${disabled ? "disabled" : ""}`}
          style={{ left: `${endPct}%` }}
          onMouseDown={onMouseDown("end")}
          onTouchStart={onTouchStart("end")}
          onKeyDown={handleKeyDown("end")}
          tabIndex={disabled ? -1 : 0}
          aria-label="End handle"
          disabled={disabled}
        />
      </div>

      <div className="timeline-scale">
        <span className="scale-tick scale-tick-0">0:00</span>
        <span className="scale-tick scale-tick-end">{formatTime(duration)}</span>
      </div>

      {!isValid && duration > 0 && (
        <div className="timeline-hint">
          Drag the handles to choose a valid section (min {formatTime(MIN_DURATION)}).
        </div>
      )}
    </div>
  )
}
