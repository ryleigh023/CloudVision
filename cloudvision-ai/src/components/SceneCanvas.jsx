import { useEffect, useRef } from 'react'
import { renderScene } from '../lib/render.js'

export default function SceneCanvas({ scene, layer, className }) {
  const ref = useRef(null)

  useEffect(() => {
    const canvas = ref.current
    if (!canvas) return

    renderScene(canvas, scene, layer)

    // Redraw only on a debounced window resize. We deliberately avoid
    // ResizeObserver here: renderScene resizes the canvas backing buffer, which
    // can re-trigger the observer and spin into a perpetual render loop.
    let t = 0
    const onResize = () => {
      clearTimeout(t)
      t = setTimeout(() => renderScene(canvas, scene, layer), 160)
    }
    window.addEventListener('resize', onResize)
    return () => {
      window.removeEventListener('resize', onResize)
      clearTimeout(t)
    }
  }, [scene, layer])

  return <canvas ref={ref} className={className} />
}
