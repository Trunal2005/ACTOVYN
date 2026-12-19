import { useEffect, useRef, useState, type PointerEvent } from 'react'
import { ImagePlus, ScanLine } from 'lucide-react'
import { knowledge } from '../knowledge/client'
import { publishScreenPhase } from './activity'
import { frameChanged, type Sample } from './freshness'
import './screen.css'

type Region = { id:string; text:string; x:number; y:number; width:number; height:number; confidence:number }
type Frame = { id:string; width:number; height:number; regions:Region[]; elapsed_ms:number }
type Readiness = { ready:boolean; languages:string[]; busy:boolean }
type Answer = { frame_id:string; answer:string; references:string[]; model:string | null;
  observed?:string[]; interpretation?:string; next_steps?:string[] }
type Rectangle = { x:number; y:number; width:number; height:number }
type Point = { x:number; y:number }
type LiveFrame = Sample & { capturedAt:number }
type Image = { blob:Blob; url:string; time:string; source:string; live?:LiveFrame }

const headers = { 'X-Actovyn-Screen':'1' }
const languageNames: Record<string,string> = { eng:'English', hin:'Hindi', 'eng+hin':'English + Hindi' }

function blobOf(canvas: HTMLCanvasElement) {
  return new Promise<Blob>((resolve,reject) => canvas.toBlob(
    (blob) => blob ? resolve(blob) : reject(new Error('This frame could not be encoded.')), 'image/png'))
}

function surface(width: number,height: number) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext('2d')
  if (!context) throw new Error('The browser could not create a frame canvas.')
  return {canvas,context}
}

function fitted(width:number,height:number) {
  const scale = Math.min(1,2400/Math.max(width,height))
  return {width:Math.max(1,Math.round(width*scale)),height:Math.max(1,Math.round(height*scale))}
}

function sample(source:CanvasImageSource,width:number,height:number):Sample {
  const {context} = surface(192,108)
  context.drawImage(source,0,0,192,108)
  return {width,height,pixels:context.getImageData(0,0,192,108).data}
}

export default function ScreenCoach() {
  const [readiness,setReadiness] = useState<Readiness>()
  const [language,setLanguage] = useState('eng')
  const [image,setImage] = useState<Image | null>(null)
  const [stream,setStream] = useState<MediaStream | null>(null)
  const [frame,setFrame] = useState<Frame | null>(null)
  const [answer,setAnswer] = useState<Answer | null>(null)
  const [question,setQuestion] = useState('')
  const [filter,setFilter] = useState('')
  const [selected,setSelected] = useState('')
  const [selection,setSelection] = useState<Rectangle | null>(null)
  const [busy,setBusy] = useState('')
  const [error,setError] = useState('')
  const [sharing,setSharing] = useState(false)
  const [paused,setPaused] = useState(false)
  const [historical,setHistorical] = useState(false)
  const [sourceKind,setSourceKind] = useState('Screen')
  const [profile,setProfile] = useState('original')
  const [capturing,setCapturing] = useState(false)
  const [cancelled,setCancelled] = useState(false)
  const [dragging,setDragging] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const [stale,setStale] = useState(false)
  const [unchanged,setUnchanged] = useState(false)
  const session = useRef('')
  const ownedStream = useRef<MediaStream | null>(null)
  const imageUrl = useRef('')
  const request = useRef<AbortController | null>(null)
  const video = useRef<HTMLVideoElement>(null)
  const start = useRef<Point | null>(null)
  const mounted = useRef(true)
  const generation = useRef(0)
  const lastCapture = useRef(0)
  const lastFrameDigest = useRef('')
  const isLiveImage = useRef(false)

  function releaseEvidence() {
    generation.current++
    request.current?.abort()
    setBusy('')
    if (frame || answer) setStale(true)
    setFrame(null); setAnswer(null); setSelected(''); setSelection(null)
    const active = session.current
    session.current = ''
    if (active) void knowledge(`screencoach/sessions/${active}`,{method:'DELETE',headers,keepalive:true}).catch(() => {})
  }

  function loadImage(blob:Blob, source:string, live?:LiveFrame, historicalFrame=false) {
    if (!mounted.current) return
    releaseEvidence()
    setUnchanged(false)
    if (imageUrl.current) URL.revokeObjectURL(imageUrl.current)
    imageUrl.current = URL.createObjectURL(blob)
    setHistorical(historicalFrame)
    isLiveImage.current = !!live
    setImage({blob,url:imageUrl.current,time:new Date().toISOString(),source,live})
  }

  function stopSharing() {
    ownedStream.current?.getTracks().forEach((track) => track.stop())
    ownedStream.current = null
    lastFrameDigest.current = ''
    setPaused(false)
    setStream(null)
  }

  function invalidateLive() {
    setHistorical(true)
    setStale(true)
    lastFrameDigest.current = ''
    releaseEvidence()
  }

  function liveIsCurrent() {
    if (!image?.live) return true
    const node = video.current
    if (historical || !node?.videoWidth || !node.videoHeight ||
        ownedStream.current?.getVideoTracks()[0]?.enabled!==true ||
        Date.now()-image.live.capturedAt>90_000) return false
    try { return !frameChanged(image.live,sample(node,node.videoWidth,node.videoHeight)) }
    catch { return false }
  }

  useEffect(() => {
    mounted.current = true
    const controller = new AbortController()
    void knowledge<Readiness>('screencoach/status',{signal:controller.signal}).then((status) => {
      if (controller.signal.aborted) return
      setReadiness(status)
      if (status.languages.length && !status.languages.includes('eng')) setLanguage(status.languages[0])
    }).catch((failure: Error) => { if (!controller.signal.aborted) setError(failure.message) })
    return () => {
      mounted.current = false
      generation.current++
      controller.abort()
      request.current?.abort()
      ownedStream.current?.getTracks().forEach((track) => track.stop())
      const active = session.current
      session.current = ''
      if (active) void knowledge(`screencoach/sessions/${active}`,{method:'DELETE',headers,keepalive:true}).catch(() => {})
      if (imageUrl.current) URL.revokeObjectURL(imageUrl.current)
    }
  },[])

  useEffect(() => {
    if (video.current) video.current.srcObject = stream
  },[stream])

  useEffect(() => {
    publishScreenPhase(error ? 'failed' : capturing ? 'capturing' : busy ?
      (busy==='Recognizing text locally' ? 'recognizing' : 'analyzing') : cancelled ? 'cancelled' :
      answer || frame ? 'completed' : stream ? paused ? 'paused' : 'sharing' : null)
    return () => publishScreenPhase(null)
  },[error,capturing,busy,cancelled,answer,frame,stream,paused])

  useEffect(() => {
    if (!image?.live || historical) return
    const timer = window.setInterval(() => { if (!liveIsCurrent()) invalidateLive() },350)
    return () => window.clearInterval(timer)
  },[image,stream,paused,historical,frame,answer])

  async function upload(file:File) {
    setError('')
    if (file.size>12*1024**2 || !['image/png','image/jpeg','image/webp'].includes(file.type)) {
      setError('Choose PNG, JPEG or WebP up to 12 MiB.'); return
    }
    try {
      const bitmap = await createImageBitmap(file)
      try {
        const {width,height} = fitted(bitmap.width,bitmap.height)
        const {canvas,context} = surface(width,height)
        context.fillStyle = '#fff'; context.fillRect(0,0,width,height)
        context.drawImage(bitmap,0,0,width,height)
        loadImage(await blobOf(canvas),'Screenshot')
      } finally { bitmap.close() }
    } catch { if (mounted.current) setError('The browser could not decode this screenshot.') }
  }

  async function share() {
    if (!navigator.mediaDevices?.getDisplayMedia) { setError('This browser does not offer screen sharing. Upload a screenshot.'); return }
    const revision = generation.current
    setSharing(true); setError('')
    try {
      const captured = await navigator.mediaDevices.getDisplayMedia({video:true,audio:false})
      if (!mounted.current || revision!==generation.current) { captured.getTracks().forEach((track) => track.stop()); return }
      if (isLiveImage.current) invalidateLive()
      stopSharing()
      ownedStream.current = captured
      setStream(captured)
      const track = captured.getVideoTracks()[0]
      const kind = track?.getSettings().displaySurface
      setSourceKind(kind==='browser' ? 'Browser tab' : kind==='window' ? 'Window' : kind==='monitor' ? 'Display' : 'Screen')
      track?.addEventListener('ended',() => {
        if (ownedStream.current===captured) {
          if (isLiveImage.current) invalidateLive()
          stopSharing()
        }
      },{once:true})
    } catch { if (mounted.current) setError('Screen sharing was declined or is unavailable. You can upload a screenshot.') }
    finally { if (mounted.current) setSharing(false) }
  }

  async function capture() {
    const node = video.current
    if (!node || node.readyState<HTMLMediaElement.HAVE_CURRENT_DATA || !node.videoWidth || !node.videoHeight ||
        paused || capturing || performance.now()-lastCapture.current<900) return
    const owned = ownedStream.current
    const revision = generation.current
    lastCapture.current = performance.now()
    setCapturing(true); setCancelled(false)
    try {
      const {width,height} = fitted(node.videoWidth,node.videoHeight)
      const {canvas,context} = surface(width,height)
      context.drawImage(node,0,0,width,height)
      const snapshot = {...sample(node,node.videoWidth,node.videoHeight),capturedAt:Date.now()}
      const blob = await blobOf(canvas)
      const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer()))
      const digest = Array.from(bytes,(byte) => byte.toString(16).padStart(2,'0')).join('')
      if (revision!==generation.current || !owned?.getVideoTracks()[0]?.enabled) return
      if (owned===ownedStream.current && digest!==lastFrameDigest.current) {
        lastFrameDigest.current = digest
        loadImage(blob,'Shared frame',snapshot)
      } else if (owned===ownedStream.current) setUnchanged(true)
    } catch { setError('The current shared frame could not be captured.') }
    finally { if (mounted.current) setCapturing(false) }
  }

  function point(event:PointerEvent<HTMLElement>):Point {
    const box = event.currentTarget.getBoundingClientRect()
    return {x:Math.min(1,Math.max(0,(event.clientX-box.x)/box.width)),
            y:Math.min(1,Math.max(0,(event.clientY-box.y)/box.height))}
  }

  async function applySelection(mode:'crop'|'redact') {
    if (!image || !selection) return
    setError('')
    const revision = generation.current
    try {
      const bitmap = await createImageBitmap(image.blob)
      try {
        const x = Math.floor(selection.x*bitmap.width), y = Math.floor(selection.y*bitmap.height)
        const w = Math.min(bitmap.width-x,Math.ceil(selection.width*bitmap.width)+1)
        const h = Math.min(bitmap.height-y,Math.ceil(selection.height*bitmap.height)+1)
        if (w<12 || h<12) { setError('Select a larger region.'); return }
        const {canvas,context} = surface(mode==='crop' ? w : bitmap.width,mode==='crop' ? h : bitmap.height)
        if (mode==='crop') context.drawImage(bitmap,x,y,w,h,0,0,w,h)
        else {
          context.drawImage(bitmap,0,0); context.fillStyle = '#15171a'
          context.fillRect(x,y,w,h)
        }
        const blob = await blobOf(canvas)
        if (revision===generation.current) loadImage(blob,mode==='crop' ? 'Cropped frame' : 'Redacted frame',image.live,historical)
      } finally { bitmap.close() }
    } catch { setError('The selected region could not be edited.') }
  }

  async function analyze() {
    if (!image || busy) return
    if (!liveIsCurrent()) { invalidateLive(); return }
    releaseEvidence()
    const revision = generation.current
    const controller = new AbortController()
    request.current = controller
    setBusy('Recognizing text locally'); setError(''); setCancelled(false)
    try {
      const created = await knowledge<{id:string}>('screencoach/sessions',{method:'POST',headers})
      if (revision!==generation.current) {
        void knowledge(`screencoach/sessions/${created.id}`,{method:'DELETE',headers}).catch(() => {})
        return
      }
      session.current = created.id
      const params = new URLSearchParams({language,live:String(!!image.live),profile})
      const result = await knowledge<Frame>(`screencoach/sessions/${created.id}/frames?${params}`,{
        method:'POST',headers:{...headers,'Content-Type':'image/png'},body:image.blob,signal:controller.signal,
      })
      if (revision===generation.current) {
        if (!liveIsCurrent()) { invalidateLive(); return }
        setFrame(result); setStale(false)
      }
    } catch (failure) {
      if (revision===generation.current && !controller.signal.aborted) setError((failure as Error).message)
    } finally { if (revision===generation.current) setBusy('') }
  }

  async function ask() {
    if (!frame || !session.current || !question.trim() || busy) return
    if (!liveIsCurrent()) { invalidateLive(); return }
    const revision = generation.current
    const controller = new AbortController()
    request.current = controller
    setBusy('Checking current-frame evidence'); setError(''); setAnswer(null); setCancelled(false)
    try {
      const result = await knowledge<Answer>(`screencoach/sessions/${session.current}/ask`,{
        method:'POST',headers:{...headers,'Content-Type':'application/json'},
        body:JSON.stringify({frame_id:frame.id,question}),signal:controller.signal,
      })
      if (revision===generation.current && result.frame_id===frame.id) {
        if (!liveIsCurrent()) { invalidateLive(); return }
        setAnswer(result); setSelected(result.references[0] ?? '')
      }
    } catch (failure) {
      if (revision===generation.current && !controller.signal.aborted) setError((failure as Error).message)
    } finally { if (revision===generation.current) setBusy('') }
  }

  function clear() {
    releaseEvidence(); stopSharing(); setImage(null); setStale(false); setError(''); setQuestion(''); setFilter('')
    setUnchanged(false)
    setCancelled(false)
    setHistorical(false)
    isLiveImage.current = false
    if (imageUrl.current) URL.revokeObjectURL(imageUrl.current)
    imageUrl.current = ''
  }

  const visible = frame?.regions.filter((region) => region.text.toLowerCase().includes(filter.toLowerCase())) ?? []
  const focus = frame?.regions.find((region) => region.id===selected) ?? (filter ? visible[0] : undefined)
  const languageOptions = readiness ? [...readiness.languages,...(readiness.languages.length===2 ? ['eng+hin'] : [])] : []
  return <div className="module-page screen-page" onPaste={(event) => {
    const file = Array.from(event.clipboardData.files).find((item) => item.type.startsWith('image/'))
    if (file) { event.preventDefault(); void upload(file) }
  }}>
    <header className="page-heading" data-vyn-guide="screen-coach"><h1>ScreenCoach</h1>
      <p>Share a screen or upload a screenshot. Inspect and redact the frame before asking VYN to explain its visible text.</p></header>
    <div className="screen-layout">
      <section className="workspace-surface screen-panel screen-preview" aria-label="Screen preview" data-vyn-reserved
        onDragOver={(event) => { if (event.dataTransfer.types.includes('Files')) { event.preventDefault(); setDragging(true) } }}
        onDragLeave={(event) => { if (!(event.relatedTarget instanceof Node) || !event.currentTarget.contains(event.relatedTarget)) setDragging(false) }}
        onDrop={(event) => {
          event.preventDefault(); setDragging(false)
          if (event.dataTransfer.files[0]) void upload(event.dataTransfer.files[0])
        }}>
        <h2>Frame preview</h2>
        <div className="screen-controls">
          <input ref={fileInput} type="file" aria-label="Screenshot" accept="image/png,image/jpeg,image/webp" hidden
            onChange={(event) => { if (event.target.files?.[0]) void upload(event.target.files[0]); event.target.value='' }} />
          {(image || stream) && <button type="button" className="button button-outline" onClick={() => fileInput.current?.click()}>
            <ImagePlus size={17} /> Upload screenshot</button>}
          {stream ? <>
            <button className="button button-outline" type="button" onClick={() => { if (image?.live) invalidateLive(); stopSharing() }}>Stop sharing</button>
            <button className="button button-outline" type="button" disabled={sharing} onClick={() => void share()}>Switch shared surface</button>
            <button className="button button-outline" type="button" onClick={() => {
              const track = ownedStream.current?.getVideoTracks()[0]
              if (!track) return
              track.enabled = paused
              setPaused(!paused)
              if (paused) void video.current?.play().catch(() => {})
              if (!paused && image?.live) invalidateLive()
            }}>{paused ? 'Resume sharing' : 'Pause sharing'}</button>
            <button className="button button-outline" type="button" disabled={paused || capturing} onClick={() => void capture()}>Capture current frame</button>
          </> : <button className="button button-outline" type="button" disabled={sharing} onClick={() => void share()}>Share a screen</button>}
        </div>
        {stream && <><p role="status">{paused ? 'Sharing paused' : 'Sharing active'} · {sourceKind} · capture is manual</p>
          <video ref={video} muted autoPlay playsInline hidden={paused} aria-label="Live shared screen" /></>}
        {image ? <>
          <p className="response-meta">{image.source} · {new Date(image.time).toLocaleTimeString()}</p>
          <div className="screen-image" role="group" tabIndex={0} aria-label="Select a crop or redaction"
            aria-describedby="screen-selection-help" onKeyDown={(event) => {
              if (event.key==='Escape') { setSelection(null); return }
              const offsets:Record<string,Point> = {ArrowLeft:{x:-.01,y:0},ArrowRight:{x:.01,y:0},
                ArrowUp:{x:0,y:-.01},ArrowDown:{x:0,y:.01}}
              const offset = offsets[event.key]
              if (!offset) return
              event.preventDefault()
              setSelection((current) => {
                const box = current ?? {x:.4,y:.4,width:.2,height:.2}
                const clamp = (value:number,min:number,max:number) => Math.max(min,Math.min(max,value))
                if (event.shiftKey) return {...box,width:clamp(box.width+offset.x,.02,1-box.x),
                  height:clamp(box.height+offset.y,.02,1-box.y)}
                return {...box,x:clamp(box.x+offset.x,0,1-box.width),y:clamp(box.y+offset.y,0,1-box.height)}
              })
            }} onPointerDown={(event) => {
            if (event.button!==0) return
            start.current = point(event); setSelection(null)
            event.currentTarget.setPointerCapture(event.pointerId)
          }} onPointerMove={(event) => {
            if (!start.current) return
            const end=point(event), origin=start.current
            setSelection({x:Math.min(end.x,origin.x),y:Math.min(end.y,origin.y),
              width:Math.abs(end.x-origin.x),height:Math.abs(end.y-origin.y)})
          }} onPointerUp={(event) => {
            const origin=start.current
            start.current=null
            if (!origin || !frame) return
            const end=point(event)
            if (Math.hypot(origin.x-end.x,origin.y-end.y)>.008) return
            const x=end.x*frame.width, y=end.y*frame.height
            const hit=frame.regions.find((region) => x>=region.x && x<=region.x+region.width && y>=region.y && y<=region.y+region.height)
            if (hit) { setSelected(hit.id); setSelection(null) }
          }} onPointerCancel={() => { start.current=null }}>
            <img alt="Current screen frame" draggable={false} src={image.url} />
            {selection && <span className="screen-selection" style={{left:`${selection.x*100}%`,top:`${selection.y*100}%`,width:`${selection.width*100}%`,height:`${selection.height*100}%`}} />}
            {focus && frame && <span aria-label={`Highlighted region ${focus.id}`} className="screen-highlight" style={{
              left:`${focus.x/frame.width*100}%`,top:`${focus.y/frame.height*100}%`,
              width:`${focus.width/frame.width*100}%`,height:`${focus.height/frame.height*100}%`,
            }} />}
          </div>
          <p id="screen-selection-help" className="response-meta">Drag to select a region. With the preview focused, use arrows to move the selection, Shift with arrows to resize, or Escape to clear.</p>
          <div className="screen-controls">
            <button className="button button-outline" type="button" disabled={!selection} onClick={() => void applySelection('redact')}>Redact selection</button>
            <button className="button button-outline" type="button" disabled={!selection} onClick={() => void applySelection('crop')}>Crop to selection</button>
          </div>
        </> : <button type="button" className="screen-drop" data-dragging={dragging} onClick={() => fileInput.current?.click()}>
          <ImagePlus size={22} /><strong>Upload screenshot</strong>
          <span>Drop or paste a PNG, JPEG or WebP up to 12 MiB.</span>
        </button>}
        <div className="screen-controls">
          <label>OCR language <select aria-label="OCR language" value={language} onChange={(event) => setLanguage(event.target.value)}>
            {languageOptions.map((item) => <option value={item} key={item}>{languageNames[item]}</option>)}
          </select></label>
          <label>Preprocessing <select value={profile} onChange={(event) => setProfile(event.target.value)}>
            <option value="original">Original</option><option value="gray">Grayscale</option><option value="contrast">Contrast</option>
            <option value="threshold">Threshold</option><option value="denoise">Denoise</option><option value="upscale">Upscale</option>
            <option value="low-contrast">Low-contrast scan</option>
          </select></label>
          <button className="button button-primary" type="button" disabled={!image || historical || !readiness?.ready || !!busy} onClick={() => void analyze()}>Analyze frame</button>
          {busy && <button className="button button-outline" type="button" onClick={() => {releaseEvidence(); setCancelled(true)}}>Cancel analysis</button>}
          <button className="button button-outline" type="button" disabled={!image && !stream} onClick={clear}>Clear session</button>
        </div>
        {readiness && !readiness.ready && <p role="alert">Local OCR setup is required.</p>}
        {stale && <p className="response-meta">Earlier guidance is historical. {historical ? 'Capture a fresh frame for current evidence.' : 'Analyze this frame for current evidence.'}</p>}
        {unchanged && <p role="status">The shared frame is unchanged.</p>}
        {busy && <p role="status">{busy}…</p>}
        {cancelled && <p role="status">Analysis cancelled.</p>}
        {error && <p role="alert">{error}</p>}
      </section>
      <section className="workspace-surface screen-panel screen-conversation" aria-label="Ask VYN" data-vyn-reserved>
        <h2>Ask VYN</h2>
        {frame ? <>
          <form className="knowledge-form" onSubmit={(event) => { event.preventDefault(); void ask() }}>
            <label>Question about this frame<textarea aria-label="Question about this frame" maxLength={350} value={question}
              onChange={(event) => setQuestion(event.target.value)} /></label>
            <button className="button button-primary" disabled={!!busy || question.trim().length<3}>Ask from this frame</button>
          </form>
          {answer && <section aria-label="Screen guidance"><h3>Screen guidance</h3>
            {answer.observed?.length ? <><h4>Observed text</h4><ul>{answer.observed.map((line,index) => <li key={index}>{line}</li>)}</ul></> : null}
            <p className="screen-answer">{answer.interpretation || answer.answer}</p>
            {answer.next_steps?.length ? <><h4>Suggested checks</h4><ul>{answer.next_steps.map((step) => <li key={step}>{step}</li>)}</ul></> : null}
            {answer.model && <p className="response-meta">Evidence selected by local {answer.model}</p>}
            <div className="screen-controls">{answer.references.map((reference) =>
              <button className="button button-outline" key={reference} onClick={() => setSelected(reference)}>{reference}</button>)}</div>
          </section>}
        </> : <div className="screen-conversation-empty"><ScanLine size={24} aria-hidden />
          <p>Analyze a frame to ask a question about its visible text.</p>
        </div>}
      </section>
      <section className="workspace-surface screen-panel" aria-label="Screen evidence" data-vyn-reserved>
        <h2>Recognized text</h2>
        {frame ? <>
          <p className="response-meta">{frame.regions.length} regions · {frame.elapsed_ms} ms · Review OCR text before using it.</p>
          {frame.regions.some((region) => region.confidence<60) && <p className="screen-quality" role="status">Some text is hard to read. Try cropping or using a clearer image.</p>}
          <label>Find text <input aria-label="Find recognized text" value={filter} onChange={(event) => { setFilter(event.target.value); setSelected('') }} /></label>
          <ul className="screen-regions">
            {visible.map((region) => <li key={region.id}>
              <button type="button" aria-pressed={focus?.id===region.id} onClick={() => setSelected(region.id)}>
                <span>{region.id} · {region.text}</span><small>{region.confidence<60 ? 'Review suggested · ' : ''}{region.confidence}%</small>
              </button>
            </li>)}
          </ul>
          {!visible.length && <p className="response-meta">No recognized text matches the current selection.</p>}
        </> : <p className="response-meta">Analyze a frame to inspect its text and answer a question from highlighted evidence.</p>}
      </section>
    </div>
  </div>
}
