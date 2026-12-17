import { useEffect, useRef, useState } from 'react'
import { ArrowRight, Captions, Download, Film } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Brand } from '../../components/Brand'
import './demo.css'

type Cut = 'full' | 'short'
type Chapter = { title: string; start: number; end: number }
type Story = { seconds: number; chapters: Chapter[]; transcript: { title: string; lines: string[] }[] }
type Catalog = Record<Cut, Story>
type Availability = Record<Cut, boolean>

const cuts = {
  full: { label: 'Complete walkthrough', file: 'ACTOVYN-full-walkthrough' },
  short: { label: 'Product showcase', file: 'ACTOVYN-product-showcase' },
} as const
const assets = '/assets/demo'
const release = 'https://github.com/Trunal2005/ACTOVYN/releases/tag/v0.1.0-rc.1'
const duration = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`

export function ProductDemo() {
  const [cut, setCut] = useState<Cut>('full')
  const [data, setData] = useState<Catalog>()
  const [availability, setAvailability] = useState<Availability>()
  const [failed, setFailed] = useState(false)
  const [captions, setCaptions] = useState(true)
  const [activeTime, setActiveTime] = useState(0)
  const video = useRef<HTMLVideoElement>(null)
  const pendingSeek = useRef<number | null>(null)
  const current = data?.[cut]

  useEffect(() => {
    const controller = new AbortController()
    const read = async <T,>(url: string): Promise<T> => {
      const response = await fetch(url, { signal: controller.signal })
      if (!response.ok) throw new Error('Demonstration file unavailable')
      return response.json()
    }
    void read<Catalog>(`${assets}/chapters.json`).then(setData, () => {})
    void read<Availability>('/demo-media/status').then(setAvailability, () => {
      if (!controller.signal.aborted) setAvailability({ full: false, short: false })
    })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const element = video.current
    if (element?.textTracks.length) element.textTracks[0].mode = captions ? 'showing' : 'disabled'
  }, [cut, captions, availability, failed])

  function select(next: Cut) {
    if (next === cut && !failed) return
    pendingSeek.current = null
    setActiveTime(0)
    setFailed(false)
    setCut(next)
  }

  function seek(time: number) {
    if (!video.current) return
    if (video.current.readyState >= 1) {
      video.current.currentTime = time
    } else {
      pendingSeek.current = time
      video.current.load()
    }
  }

  return <div className="product-demo">
    <header className="demo-nav"><Brand /><Link className="button button-primary" to="/workspace">Launch workspace <ArrowRight size={16} aria-hidden="true" /></Link></header>
    <main>
      <div className="demo-heading"><h1>Watch ACTOVYN in action</h1>
        <p>Follow a synthetic dispatch project through evidence, review, a local action and export. Recorded in the running application.</p></div>
      <nav className="demo-cuts" aria-label="Demonstration video">
        {(Object.keys(cuts) as Cut[]).map(key => <button key={key} className="button button-outline" aria-pressed={cut === key}
          onClick={() => select(key)}><Film size={16} aria-hidden="true" /> {cuts[key].label}
          {data?.[key] && <small>{duration(data[key].seconds)}</small>}</button>)}
      </nav>
      <div className="demo-layout">
        <section aria-label={cuts[cut].label}>
          {availability?.[cut] && !failed ? <video key={cut} ref={video} controls playsInline preload="none"
            poster={`${assets}/poster.webp`} aria-label={`Play ${cuts[cut].label}`}
            src={`/demo-media/${cut}.mp4`}
            onTimeUpdate={event => setActiveTime(event.currentTarget.currentTime)}
            onLoadedMetadata={event => {
              if (pendingSeek.current !== null) {
                event.currentTarget.currentTime = pendingSeek.current
                pendingSeek.current = null
              }
            }}
            onError={() => setFailed(true)}>
            <track kind="captions" srcLang="en" label="English" src={`${assets}/${cuts[cut].file}.vtt`} default />
          </video> : <div className="demo-placeholder">
            <img src={`${assets}/poster.webp`} alt="" />
            <div>{availability ? <><strong>Local video unavailable</strong>
              <p>Provision the verified release file, then reload this page.</p><code>python scripts/demo_video/provision.py</code></>
              : <p role="status">Checking for the local video…</p>}</div>
          </div>}
          <div className="demo-tools">
            {availability?.[cut] && !failed && <button className="button button-outline" aria-pressed={captions} onClick={() => setCaptions(!captions)}>
              <Captions size={16} aria-hidden="true" /> English captions</button>}
            <a className="button button-outline" href={release}><Download size={16} aria-hidden="true" /> Release downloads</a>
          </div>
        </section>
        {current && <aside><h2>Chapters</h2><ol>{current.chapters.map(chapter => <li key={chapter.title}>
          <button disabled={!availability?.[cut] || failed} aria-current={activeTime >= chapter.start && activeTime < chapter.end ? 'location' : undefined}
            onClick={() => seek(chapter.start)}><span>{duration(chapter.start)}</span>{chapter.title}</button></li>)}</ol></aside>}
      </div>
      {current && <details className="demo-transcript"><summary>Read the transcript</summary>
        {current.transcript.map(section => <section key={section.title}><h2>{section.title}</h2>
          {section.lines.map(line => <p key={line}>{line}</p>)}</section>)}</details>}
    </main>
  </div>
}
