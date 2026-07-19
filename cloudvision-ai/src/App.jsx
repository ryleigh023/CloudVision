import { useEffect, useMemo, useRef, useState } from 'react'
import { SCENES, PIPELINE } from './data/scenes.js'
import CompareSlider from './components/CompareSlider.jsx'
import SceneCanvas from './components/SceneCanvas.jsx'
import IndiaMap from './components/IndiaMap.jsx'

const LAYERS = [
  { key: 'clear', label: 'Reconstructed' },
  { key: 'flood', label: 'Flood map' },
  { key: 'landcover', label: 'Land cover' },
  { key: 'confidence', label: 'Confidence' },
]

const HAZARD_COLOR = { flood: '#38bdf8', landslide: '#f87171', terrain: '#cbd5e1' }

function HazardIcon({ kind, size = 15 }) {
  const c = HAZARD_COLOR[kind] || '#cbd5e1'
  const p = {
    className: 'hz', width: size, height: size, viewBox: '0 0 16 16',
    fill: 'none', stroke: c, strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round',
  }
  if (kind === 'flood') {
    const wave = 'c1.3-1.4 2.6-1.4 3.9 0s2.6 1.4 3.9 0 2.6-1.4 3.9 0'
    return (
      <svg {...p}>
        <path d={'M1.3 5' + wave} />
        <path d={'M1.3 8.5' + wave} />
        <path d={'M1.3 12' + wave} />
      </svg>
    )
  }
  if (kind === 'terrain') {
    return (
      <svg {...p}>
        <path d="M1.3 13.2l3.6-6 2.2 3.1L9.6 4.8l5.1 8.4z" />
      </svg>
    )
  }
  return (
    <svg {...p}>
      <path d="M2 13.4h12" />
      <path d="M13 13.4 4.4 3.6" />
      <path d="M6.6 6.3 5.2 8.1M9.3 7.9 7.9 9.7" />
    </svg>
  )
}

function fmtDate(iso) {
  return new Date(iso).toLocaleString('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

export default function App() {
  const [activeId, setActiveId] = useState(SCENES[0].id)
  const [layer, setLayer] = useState('clear')
  const [runStep, setRunStep] = useState(PIPELINE.length) // done by default
  const timerRef = useRef(null)

  const scene = useMemo(() => SCENES.find((s) => s.id === activeId), [activeId])
  const running = runStep < PIPELINE.length

  const runReconstruction = () => {
    clearInterval(timerRef.current)
    setLayer('clear')
    setRunStep(0)
    timerRef.current = setInterval(() => {
      setRunStep((s) => {
        if (s + 1 >= PIPELINE.length) {
          clearInterval(timerRef.current)
          return PIPELINE.length
        }
        return s + 1
      })
    }, 520)
  }

  useEffect(() => () => clearInterval(timerRef.current), [])
  // reset pipeline view when switching scenes (already reconstructed)
  useEffect(() => { clearInterval(timerRef.current); setRunStep(PIPELINE.length); setLayer('clear') }, [activeId])

  const a = scene.analysis
  const fleet = { optical: SCENES.length, sar: SCENES.filter((s) => s.fusion.sar).length }

  return (
    <div className="app">
      <div className="aurora" aria-hidden />

      <header className="topbar glass">
        <div className="brand">
          <div className="brand-mark">
            <span className="brand-orbit" />
            <span className="brand-dot" />
          </div>
          <div>
            <h1>CloudVision AI</h1>
            <p>Optical × SAR reconstruction engine</p>
          </div>
        </div>
        <div className="topbar-meta">
          <span className="chip"><i className="pulse" /> {fleet.optical} LISS-IV AOIs</span>
          <span className="chip">Sentinel-1 SAR linked</span>
          <span className="chip chip-live">Live · monsoon watch</span>
        </div>
      </header>

      <div className="layout">
        <aside className="sidebar glass">
          <IndiaMap activeId={activeId} onSelect={setActiveId} />
          <div className="side-head">
            <h2>Areas of Interest</h2>
            <span>{SCENES.length} scenes · cloud-affected</span>
          </div>
          <ul className="scene-list">
            {SCENES.map((s) => (
              <li key={s.id}>
                <button
                  className={'scene-item' + (s.id === activeId ? ' active' : '')}
                  onClick={() => setActiveId(s.id)}
                >
                  <SceneCanvas scene={s} layer="cloudy" className="thumb" />
                  <div className="scene-item-body">
                    <div className="scene-item-top">
                      <span className="scene-name"><HazardIcon kind={s.hazardKind} size={13} /> {s.name}</span>
                      <span className={'cloud-badge cc-' + (s.cloudCover > 80 ? 'hi' : s.cloudCover > 65 ? 'mid' : 'lo')}>
                        {s.cloudCover}% ☁
                      </span>
                    </div>
                    <div className="scene-sub">{s.region} · {s.hazard}</div>
                  </div>
                </button>
              </li>
            ))}
          </ul>
          <div className="side-foot">
            <div className="mini-stat"><b>{fleet.sar}</b><span>SAR passes fused</span></div>
            <div className="mini-stat"><b>4.2d</b><span>avg revisit saved</span></div>
          </div>
        </aside>

        <main className="main">
          <section className="scene-header glass">
            <div>
              <div className="crumb">{scene.region} · {scene.lat.toFixed(2)}°N {scene.lon.toFixed(2)}°E</div>
              <h2><HazardIcon kind={scene.hazardKind} size={20} /> {scene.name}</h2>
              <p className="scene-headline">{a.headline}</p>
            </div>
            <div className="scene-header-meta">
              <div><span>Acquired</span><b>{fmtDate(scene.acquired)}</b></div>
              <div><span>Sensor</span><b>{scene.sensor}</b></div>
              <div><span>Obstruction</span><b>{scene.haze}</b></div>
            </div>
          </section>

          <section className="viewer glass">
            <div className="viewer-toolbar">
              <div className="layer-toggle">
                {LAYERS.map((l) => (
                  <button
                    key={l.key}
                    className={layer === l.key ? 'active' : ''}
                    onClick={() => setLayer(l.key)}
                    disabled={running}
                  >
                    {l.label}
                  </button>
                ))}
              </div>
              <button className="run-btn" onClick={runReconstruction} disabled={running}>
                {running ? 'Reconstructing…' : 'Re-run reconstruction'}
              </button>
            </div>

            <CompareSlider scene={scene} rightLayer={running ? 'cloudy' : layer} />

            <div className={'pipeline' + (running ? ' is-running' : '')}>
              {PIPELINE.map((p, i) => (
                <div key={p.key} className={'pipe-step' + (i < runStep ? ' done' : i === runStep && running ? ' active' : '')}>
                  <span className="pipe-index">{i < runStep ? '✓' : i + 1}</span>
                  <div>
                    <b>{p.label}</b>
                    <span>{p.note}</span>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <div className="grid">
            <section className="card glass metrics-card">
              <h3>Reconstruction quality</h3>
              <div className="gauge">
                <Ring value={scene.reconstruction.confidence} />
                <div className="gauge-caption">
                  <b>{scene.reconstruction.confidence}%</b>
                  <span>mean confidence</span>
                </div>
              </div>
              <div className="metric-row">
                <div><span>SSIM vs. clear-sky</span><b>{scene.reconstruction.ssim}</b></div>
                <div><span>Cloud removed</span><b>{scene.cloudCover}%</b></div>
                <div><span>Revisit saved</span><b>{scene.reconstruction.revisitSaved}</b></div>
                <div><span>Method</span><b>{scene.reconstruction.method}</b></div>
              </div>
            </section>

            <section className="card glass">
              <h3>Fusion inputs</h3>
              <ul className="fusion">
                <li className="ok"><span>LISS-IV optical</span><b>Primary · 5.8 m</b></li>
                <li className={scene.fusion.sar ? 'ok' : ''}><span>Sentinel-1 SAR</span><b>{scene.fusion.sarPass}</b></li>
                <li className="ok"><span>Historical priors</span><b>{scene.fusion.historical} cloud-free scenes</b></li>
                <li className="ok"><span>CartoDEM</span><b>Terrain conditioning</b></li>
              </ul>
              <div className="legend">
                <span><i style={{ background: '#22c55e' }} /> ≥85% reliable</span>
                <span><i style={{ background: '#eab308' }} /> 70–85%</span>
                <span><i style={{ background: '#ef4444' }} /> &lt;70% — flag revisit</span>
              </div>
            </section>

            <section className="card glass">
              <h3>Land cover classification</h3>
              <div className="bars">
                {a.landcover.map((c) => (
                  <div className="bar-row" key={c.label}>
                    <span className="bar-label"><i style={{ background: c.color }} />{c.label}</span>
                    <div className="bar-track"><div className="bar-fill" style={{ width: c.pct + '%', background: c.color }} /></div>
                    <span className="bar-val">{c.pct}%</span>
                  </div>
                ))}
              </div>
            </section>

            <section className="card glass">
              <h3>Impact analysis</h3>
              <div className="impact">
                <div className="impact-stat">
                  <b>{a.flooded}%</b><span>area inundated</span>
                </div>
                <div className="impact-stat">
                  <b className={'road-' + a.roads.status}>{a.roads.blocked}/{a.roads.total}</b>
                  <span>road segments blocked</span>
                </div>
                <div className="impact-stat">
                  <b>{a.confidence}%</b><span>analysis confidence</span>
                </div>
              </div>
              <ul className="alerts">
                {a.alerts.map((al, i) => (
                  <li key={i} className={'alert alert-' + al.level}>
                    <span className="alert-dot" />{al.text}
                  </li>
                ))}
              </ul>
              <button className="export">Export GeoTIFF + analysis report</button>
            </section>
          </div>
        </main>
      </div>
      <footer className="foot">
        CloudVision AI · MVP demo · procedurally-rendered mock imagery · LISS-IV × Sentinel-1 × temporal fusion
      </footer>
    </div>
  )
}

function Ring({ value }) {
  const r = 46
  const c = 2 * Math.PI * r
  const off = c * (1 - value / 100)
  const color = value >= 85 ? '#34d399' : value >= 70 ? '#fbbf24' : '#f87171'
  return (
    <svg viewBox="0 0 120 120" className="ring">
      <circle cx="60" cy="60" r={r} className="ring-bg" />
      <circle
        cx="60" cy="60" r={r} className="ring-fg"
        stroke={color}
        strokeDasharray={c}
        strokeDashoffset={off}
        transform="rotate(-90 60 60)"
      />
    </svg>
  )
}
