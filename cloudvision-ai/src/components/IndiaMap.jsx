import { useState } from 'react'
import { SCENES } from '../data/scenes.js'

// A self-contained "AOI locator" — plots every scene onto a stylized India
// silhouette by its real lat/lon. The outline and the pins share one
// projection, so pins always land in the geographically-correct spot.

const FRAME = { lonMin: 67, lonMax: 98, latMin: 5.5, latMax: 37 }
const W = 300
const H = 340

// Coarse India border, clockwise from NW Kashmir, as [lon, lat] vertices.
const INDIA = [
  [74.0, 34.6], [76.5, 34.8], [78.6, 34.6], [79.2, 32.5], [80.1, 30.2],
  [81.5, 30.4], [83.0, 29.2], [85.2, 28.2], [88.1, 27.2], [88.7, 26.5],
  [89.7, 26.7], [92.0, 27.9], [94.5, 27.6], [96.0, 27.7], [97.4, 28.3],
  [97.0, 27.0], [96.2, 24.5], [94.6, 24.1], [93.4, 24.0], [92.6, 22.2],
  [91.2, 23.7], [89.1, 22.0], [88.0, 21.6], [86.7, 20.7], [85.0, 19.5],
  [84.0, 18.0], [82.3, 16.9], [80.9, 15.7], [80.3, 13.1], [79.9, 11.6],
  [79.4, 10.3], [78.2, 8.9], [77.5, 8.1], [76.6, 9.4], [75.9, 11.7],
  [74.9, 13.0], [74.1, 14.8], [73.5, 16.2], [72.9, 18.0], [72.8, 19.2],
  [72.6, 20.8], [72.0, 21.5], [70.4, 20.9], [69.0, 22.2], [68.2, 23.2],
  [68.9, 24.3], [70.4, 24.6], [71.0, 27.6], [72.3, 28.5], [73.6, 30.0],
  [74.6, 32.4],
]

const LANKA = [
  [80.0, 9.6], [81.2, 8.5], [81.9, 7.0], [81.2, 6.0], [80.1, 6.2], [79.7, 8.0],
]

const HAZARD_COLOR = { flood: '#38bdf8', landslide: '#f87171', terrain: '#cbd5e1' }

function project([lon, lat]) {
  const x = ((lon - FRAME.lonMin) / (FRAME.lonMax - FRAME.lonMin)) * W
  const y = ((FRAME.latMax - lat) / (FRAME.latMax - FRAME.latMin)) * H
  return [x, y]
}

function toPath(pts) {
  return pts.map((p, i) => (i ? 'L' : 'M') + project(p).map((n) => n.toFixed(1)).join(' ')).join(' ') + ' Z'
}

const GRAT_LON = [70, 75, 80, 85, 90, 95]
const GRAT_LAT = [10, 15, 20, 25, 30, 35]

export default function IndiaMap({ activeId, onSelect }) {
  const [hover, setHover] = useState(null)
  const shown = hover || activeId

  return (
    <div className="locator">
      <div className="locator-head">
        <h2>AOI Locator</h2>
        <span>Indian subcontinent · {SCENES.length} pins</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="india" role="img" aria-label="Map of AOIs across India">
        <defs>
          <linearGradient id="landfill" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="rgba(90,209,255,0.10)" />
            <stop offset="1" stopColor="rgba(124,107,255,0.07)" />
          </linearGradient>
        </defs>

        {/* graticule */}
        <g className="graticule">
          {GRAT_LON.map((lon) => {
            const [x] = project([lon, 0])
            return <line key={'x' + lon} x1={x} y1="0" x2={x} y2={H} />
          })}
          {GRAT_LAT.map((lat) => {
            const [, y] = project([0, lat])
            return <line key={'y' + lat} x1="0" y1={y} x2={W} y2={y} />
          })}
        </g>

        <path d={toPath(INDIA)} className="landmass" />
        <path d={toPath(LANKA)} className="landmass landmass-soft" />

        {/* pins */}
        {SCENES.map((s) => {
          const [x, y] = project([s.lon, s.lat])
          const color = HAZARD_COLOR[s.hazardKind] || '#cbd5e1'
          const active = s.id === shown
          const isActive = s.id === activeId
          return (
            <g
              key={s.id}
              className={'pin' + (active ? ' is-hover' : '') + (isActive ? ' is-active' : '')}
              transform={`translate(${x} ${y})`}
              onClick={() => onSelect(s.id)}
              onMouseEnter={() => setHover(s.id)}
              onMouseLeave={() => setHover(null)}
            >
              {isActive && <circle r="13" className="pin-halo" style={{ stroke: color }} />}
              <circle r="9" className="pin-hit" />
              <circle r="4.6" className="pin-core" style={{ fill: color }} />
            </g>
          )
        })}
      </svg>

      <div className="locator-foot">
        {shown ? (
          (() => {
            const s = SCENES.find((x) => x.id === shown)
            return (
              <>
                <span className="loc-dot" style={{ background: HAZARD_COLOR[s.hazardKind] }} />
                <b>{s.name}</b>
                <span className="loc-sub">{s.region} · {s.lat.toFixed(2)}°N {s.lon.toFixed(2)}°E</span>
              </>
            )
          })()
        ) : (
          <span className="loc-sub">Hover a pin to inspect · click to open</span>
        )}
      </div>

      <div className="locator-legend">
        <span><i style={{ background: HAZARD_COLOR.flood }} /> Flood</span>
        <span><i style={{ background: HAZARD_COLOR.landslide }} /> Landslide</span>
        <span><i style={{ background: HAZARD_COLOR.terrain }} /> Terrain</span>
      </div>
    </div>
  )
}
