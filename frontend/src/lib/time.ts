export function formatTime(seconds: number | null): string {
  if (seconds == null || Number.isNaN(seconds) || seconds < 0) return "--:--"
  const total = Math.max(0, Math.floor(seconds))
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${s.toString().padStart(2, "0")}`
}

export function formatTimeHMS(seconds: number | null): string {
  if (seconds == null || Number.isNaN(seconds) || seconds < 0) return "--:--.--"
  const total = Math.max(0, Math.floor(seconds * 100))
  const m = Math.floor(total / 6000)
  const s = Math.floor((total % 6000) / 100)
  const cs = total % 100
  return `${m}:${s.toString().padStart(2, "0")}.${cs.toString().padStart(2, "0")}`
}

export function parseTime(str: string): number | null {
  if (!str) return null
  const m = str.match(/^(\d+):(\d{2})$/)
  if (!m) return null
  return Number(m[1]) * 60 + Number(m[2])
}

export function parseTimeHMS(str: string): number | null {
  if (!str) return null
  // Accept mm:ss, mm:ss.ff, hh:mm:ss.ff
  const m = str.match(/^(?:(\d+):)?(\d{1,2}):(\d{2})(?:\.(\d{1,2}))?$/)
  if (!m) return null
  const hours = Number(m[1] || 0)
  const minutes = Number(m[2])
  const secs = Number(m[3])
  const centis = Number(m[4] || 0)
  return hours * 3600 + minutes * 60 + secs + centis / 100
}

export function secondsToMMSS(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds))
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${s.toString().padStart(2, "0")}`
}

export function validateRange(
  start: number,
  end: number,
  duration: number,
  minDuration: number = 0.5,
): { valid: boolean; error: string | null } {
  if (duration <= 0) {
    return { valid: false, error: "Video duration is not available yet" }
  }
  if (start < 0) {
    return { valid: false, error: "Start must be >= 0" }
  }
  if (start >= duration) {
    return { valid: false, error: "Start must be before the end of the video" }
  }
  if (!end || end <= start) {
    return { valid: false, error: "End must be after start" }
  }
  if (end - start < minDuration) {
    return { valid: false, error: `Selection must be at least ${formatTime(minDuration)} long` }
  }
  if (end > duration) {
    return { valid: false, error: `End exceeds video duration (${formatTime(duration)})` }
  }
  return { valid: true, error: null }
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max)
}

export function percentOf(value: number, total: number): number {
  if (!total || total <= 0) return 0
  return Math.min(Math.max((value / total) * 100, 0), 100)
}
