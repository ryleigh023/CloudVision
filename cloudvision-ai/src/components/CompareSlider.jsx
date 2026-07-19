import { useRef, useState, useCallback } from 'react'
import SceneCanvas from './SceneCanvas.jsx'

// Before/after wipe: left = cloud-covered LISS-IV, right = reconstructed (or overlay).
export default function CompareSlider({ scene, rightLayer }) {
  const wrapRef = useRef(null)
  const [pos, setPos] = useState(52)

  const move = useCallback((clientX) => {
    const el = wrapRef.current
    if (!el) return
    const rect = el.getBoundingClientRect()
    const p = ((clientX - rect.left) / rect.width) * 100
    setPos(Math.min(98, Math.max(2, p)))
  }, [])

  const onPointerDown = (e) => {
    e.currentTarget.setPointerCapture?.(e.pointerId)
    move(e.clientX)
  }
  const onPointerMove = (e) => {
    if (e.buttons !== 1) return
    move(e.clientX)
  }

  return (
    <div
      ref={wrapRef}
      className="compare"
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
    >
      <div className="compare-layer">
        <SceneCanvas scene={scene} layer={rightLayer} className="scene-canvas" />
        <span className="compare-tag compare-tag-right">
          {rightLayer === 'clear' ? 'Reconstructed' : rightLayer === 'flood' ? 'Flood map' : rightLayer === 'landcover' ? 'Land cover' : 'Confidence'}
        </span>
      </div>
      <div className="compare-layer compare-clip" style={{ width: `${pos}%` }}>
        <SceneCanvas scene={scene} layer="cloudy" className="scene-canvas" />
        <span className="compare-tag compare-tag-left">Cloud-covered LISS-IV · {scene.cloudCover}%</span>
      </div>
      <div className="compare-handle" style={{ left: `${pos}%` }}>
        <div className="compare-line" />
        <div className="compare-grip" aria-hidden />
      </div>
    </div>
  )
}
