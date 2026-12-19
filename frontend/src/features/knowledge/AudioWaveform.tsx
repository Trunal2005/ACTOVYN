import { useEffect, useState } from 'react'

export function waveformPeaks(samples: Float32Array, count = 64): number[] {
  if (!samples.length || count < 1) return []
  return Array.from({ length: count }, (_, index) => {
    const start = Math.floor(index * samples.length / count)
    const end = Math.max(start + 1, Math.floor((index + 1) * samples.length / count))
    let peak = 0
    for (let sample = start; sample < end; sample++) peak = Math.max(peak, Math.abs(samples[sample] ?? 0))
    return Math.min(1, peak)
  })
}

export function AudioWaveform({ source }: { source: string }) {
  const [peaks, setPeaks] = useState<number[]>([])
  const [notice, setNotice] = useState('Show recording waveform')
  const [requested, setRequested] = useState(false)
  useEffect(() => {
    if (!requested) return
    const abort = new AbortController()
    let context: AudioContext | undefined
    async function load() {
      try {
        const response = await fetch(source, { signal: abort.signal })
        const maximum = 32 * 1024 * 1024
        const size = Number(response.headers.get('content-length'))
        if (!response.ok || !size || size > maximum) throw new Error('Waveform unavailable')
        const bytes = await response.arrayBuffer()
        if (abort.signal.aborted || bytes.byteLength > maximum) return
        context = new AudioContext()
        const decoded = await context.decodeAudioData(bytes)
        if (!abort.signal.aborted) setPeaks(waveformPeaks(decoded.getChannelData(0)))
      } catch {
        if (!abort.signal.aborted) setNotice('Waveform unavailable for this recording. Playback remains available.')
      } finally {
        if (context && context.state !== 'closed') void context.close()
      }
    }
    void load()
    return () => { abort.abort() }
  }, [requested, source])
  return <div className="meeting-waveform">
    {peaks.length ? <div role="img" aria-label="Waveform measured from decoded meeting recording, first audio channel" className="waveform-bars">
      {peaks.map((value, index) => <span key={index} style={{ height: `${Math.max(3, value * 100)}%` }} />)}
    </div> : <button type="button" className="button button-outline" disabled={requested} onClick={() => { setNotice('Reading recording locally…'); setRequested(true) }}>{notice}</button>}
  </div>
}
