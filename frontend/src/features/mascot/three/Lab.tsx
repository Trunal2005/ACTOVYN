import { useState } from 'react'
import { Link } from 'react-router-dom'
import { acts, type Act } from './poses'
import { qualities, Stage, type Quality } from './Stage'
import './stage.css'

const angles = [['Front', 0], ['Left ¾', -.65], ['Right ¾', .65], ['Side', Math.PI / 2], ['Rear', Math.PI]] as const

export function VynLab() {
  const [yaw, setYaw] = useState(0)
  const [zoom, setZoom] = useState(1)
  const [act, setAct] = useState<Act>('idle')
  const [quality, setQuality] = useState<Quality>('balanced')

  return <main className="vyn-lab">
    <header><Link to="/">ACTOVYN</Link><h1>VYN character lab</h1><p>Inspect the original procedural rig and its local joint animations.</p></header>
    <div className="lab-display"><Stage act={act} yaw={yaw} quality={quality} zoom={zoom} /></div>
    <div className="lab-controls">
      <div className="lab-angles">{angles.map(([label, angle]) => <button className="button button-outline" key={label} aria-pressed={angle === yaw} onClick={() => setYaw(angle)}>{label}</button>)}</div>
      <label>Animation <select value={act} onChange={(e) => setAct(e.target.value as Act)}>{acts.map((item) => <option key={item}>{item}</option>)}</select></label>
      <label>Quality <select value={quality} onChange={(e) => setQuality(e.target.value as Quality)}>{qualities.map((item) => <option key={item}>{item}</option>)}</select></label>
      <label>Zoom <input type="range" min=".72" max="1.30" step=".01" value={zoom} onChange={(e) => setZoom(e.target.valueAsNumber)} /></label>
    </div>
  </main>
}
