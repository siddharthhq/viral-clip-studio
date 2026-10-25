import { describe, it, expect } from "vitest"
import {
  formatTime,
  formatTimeHMS,
  parseTime,
  parseTimeHMS,
  secondsToMMSS,
  validateRange,
  clamp,
  percentOf,
} from "../src/lib/time"

describe("formatTime", () => {
  it("formats seconds as m:ss", () => {
    expect(formatTime(0)).toBe("0:00")
    expect(formatTime(5)).toBe("0:05")
    expect(formatTime(65)).toBe("1:05")
    expect(formatTime(3661)).toBe("61:01")
  })
  it("returns --:-- for null/negative", () => {
    expect(formatTime(null)).toBe("--:--")
    expect(formatTime(-5)).toBe("--:--")
  })
})

describe("formatTimeHMS", () => {
  it("formats as m:ss.ff", () => {
    expect(formatTimeHMS(5.5)).toBe("0:05.50")
    expect(formatTimeHMS(65.25)).toBe("1:05.25")
  })
  it("returns --:--.-- for null/negative", () => {
    expect(formatTimeHMS(null)).toBe("--:--.--")
    expect(formatTimeHMS(-5)).toBe("--:--.--")
  })
})

describe("parseTime", () => {
  it("parses m:ss", () => {
    expect(parseTime("0:05")).toBe(5)
    expect(parseTime("1:05")).toBe(65)
  })
  it("returns null for bad input", () => {
    expect(parseTime("")).toBe(null)
    expect(parseTime("abc")).toBe(null)
    expect(parseTime("1:5")).toBe(null)
  })
})

describe("parseTimeHMS", () => {
  it("parses mm:ss.ff", () => {
    expect(parseTimeHMS("0:05.50")).toBe(5.5)
    expect(parseTimeHMS("1:05.25")).toBe(65.25)
  })
  it("returns null for bad input", () => {
    expect(parseTimeHMS("")).toBe(null)
    expect(parseTimeHMS("abc")).toBe(null)
  })
})

describe("secondsToMMSS", () => {
  it("formats seconds as m:ss", () => {
    expect(secondsToMMSS(0)).toBe("0:00")
    expect(secondsToMMSS(5)).toBe("0:05")
    expect(secondsToMMSS(65)).toBe("1:05")
  })
})

describe("validateRange", () => {
  const duration = 10
  it("accepts valid range", () => {
    const r = validateRange(2, 5, duration)
    expect(r.valid).toBe(true)
    expect(r.error).toBeNull()
  })
  it("rejects negative start", () => {
    expect(validateRange(-1, 5, duration).valid).toBe(false)
  })
  it("rejects end <= start", () => {
    expect(validateRange(5, 5, duration).valid).toBe(false)
  })
  it("rejects end beyond duration", () => {
    expect(validateRange(0, 15, duration).valid).toBe(false)
  })
  it("rejects selection shorter than min duration", () => {
    expect(validateRange(2, 2.2, duration, 0.5).valid).toBe(false)
  })
  it("accepts selection equal to min duration", () => {
    expect(validateRange(2, 2.5, duration, 0.5).valid).toBe(true)
  })
  it("rejects when duration is 0", () => {
    expect(validateRange(0, 1, 0).valid).toBe(false)
  })
})

describe("clamp", () => {
  it("clamps within bounds", () => {
    expect(clamp(5, 0, 10)).toBe(5)
    expect(clamp(-1, 0, 10)).toBe(0)
    expect(clamp(15, 0, 10)).toBe(10)
  })
})

describe("percentOf", () => {
  it("calculates percentage", () => {
    expect(percentOf(5, 10)).toBe(50)
    expect(percentOf(0, 10)).toBe(0)
    expect(percentOf(10, 10)).toBe(100)
    expect(percentOf(5, 0)).toBe(0)
  })
})
