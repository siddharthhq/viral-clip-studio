import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import { percentOf, clamp, secondsToMMSS } from "../src/lib/time"

// Timeline calculation helpers used by TimelineRange
describe("timeline calculations", () => {
  it("percentOf maps seconds to track percentage", () => {
    expect(percentOf(0, 10)).toBe(0)
    expect(percentOf(5, 10)).toBe(50)
    expect(percentOf(10, 10)).toBe(100)
    expect(percentOf(2.5, 10)).toBe(25)
  })
  it("percentOf clamps to 0-100", () => {
    expect(percentOf(-1, 10)).toBe(0)
    expect(percentOf(15, 10)).toBe(100)
  })
  it("clamp keeps values in range", () => {
    expect(clamp(5, 0, 10)).toBe(5)
    expect(clamp(-1, 0, 10)).toBe(0)
    expect(clamp(15, 0, 10)).toBe(10)
  })
  it("secondsToMMSS formats for display", () => {
    expect(secondsToMMSS(0)).toBe("0:00")
    expect(secondsToMMSS(30)).toBe("0:30")
    expect(secondsToMMSS(90)).toBe("1:30")
  })
})

// API request handling: verify createJob sends correct body including precise flag
describe("api.createJob request shape", () => {
  let fetchMock: ReturnType<typeof vi.spyOn>

  beforeEach(() => {
    fetchMock = vi.spyOn(globalThis, "fetch")
    vi.resetModules()
    vi.stubEnv("VITE_API_BASE_URL", "http://127.0.0.1:8000")
  })

  afterEach(() => {
    fetchMock.mockReset()
    vi.unstubAllEnvs()
  })

  it("sends start, end and precise to the backend", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ id: "job-1", status: "queued", download_url: null }), {
        status: 200,
        headers: { "content-type": "application/json" },
      })
    )

    const { api } = await import("../src/services/api")
    await api.createJob({ video_id: "vid-1", start: 2, end: 5, precise: true })

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe("http://127.0.0.1:8000/api/jobs")
    expect(init!.method).toBe("POST")
    const body = JSON.parse(init!.body as string)
    expect(body).toEqual({ video_id: "vid-1", start: 2, end: 5, precise: true })
  })

  it("re-throws backend error detail on failed job creation", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "end exceeds duration" }), {
        status: 400,
        headers: { "content-type": "application/json" },
      })
    )

    const { api } = await import("../src/services/api")

    await expect(
      api.createJob({ video_id: "vid-1", start: 0, end: 9999, precise: false })
    ).rejects.toThrow("end exceeds duration")
  })

  it("does not produce [object Object] for FastAPI 422 array detail", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          detail: [
            { type: "missing", loc: ["body", "video_id"], msg: "Field required" },
            { type: "greater_than", loc: ["body", "start"], msg: "Input should be greater than or equal to 0" },
          ],
        }),
        { status: 422, headers: { "content-type": "application/json" } }
      )
    )

    const { api } = await import("../src/services/api")

    await expect(
      api.createJob({ video_id: "vid-1", start: -1, end: 5, precise: false })
    ).rejects.toThrow(/Field required/)
  })

  it("sends Content-Type: application/json header", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ id: "job-1", status: "queued", download_url: null }), {
        status: 200,
        headers: { "content-type": "application/json" },
      })
    )

    const { api } = await import("../src/services/api")
    await api.createJob({ video_id: "vid-1", start: 2, end: 5, precise: false })

    const [, init] = fetchMock.mock.calls[0]
    expect(init!.headers).toEqual(
      expect.objectContaining({ "Content-Type": "application/json" })
    )
  })

  it("api.exportUrl does not double-prefix /api/exports/", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "http://127.0.0.1:8000")
    vi.resetModules()

    const { api } = await import("../src/services/api")
    const url = api.exportUrl("abc123.mp4")
    expect(url).toBe("http://127.0.0.1:8000/api/exports/abc123.mp4")
    expect(url).not.toContain("//api/exports/")
    vi.unstubAllEnvs()
  })
})
