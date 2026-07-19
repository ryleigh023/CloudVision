// Procedural satellite-tile engine for CloudVision AI.
// Everything is derived from the scene seed so imagery is deterministic and
// distinct per region. The base layer is a real hillshaded heightfield with
// elevation-driven land cover, carved hydrology, and fBm cloud cover — no
// external image assets, keeping the MVP self-contained.

function mulberry32(seed) {
  let a = seed >>> 0
  return function () {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

// Smooth value noise on a 256×256 lattice.
function makeNoise(seed) {
  const rnd = mulberry32(seed)
  const N = 256
  const g = new Float32Array(N * N)
  for (let i = 0; i < g.length; i++) g[i] = rnd()
  const at = (x, y) => g[((y & (N - 1)) * N) + (x & (N - 1))]
  const s = (t) => t * t * (3 - 2 * t)
  return (x, y) => {
    const xi = Math.floor(x)
    const yi = Math.floor(y)
    const fx = s(x - xi)
    const fy = s(y - yi)
    const a = at(xi, yi) + (at(xi + 1, yi) - at(xi, yi)) * fx
    const b = at(xi, yi + 1) + (at(xi + 1, yi + 1) - at(xi, yi + 1)) * fx
    return a + (b - a) * fy
  }
}

function fbm(n, x, y, oct) {
  let amp = 0.5
  let f = 1
  let sum = 0
  let norm = 0
  for (let i = 0; i < oct; i++) {
    sum += amp * n(x * f, y * f)
    norm += amp
    amp *= 0.5
    f *= 2
  }
  return sum / norm
}

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v)
const mix = (a, b, t) => a + (b - a) * t
function ss(a, b, x) {
  const t = clamp((x - a) / (b - a || 1), 0, 1)
  return t * t * (3 - 2 * t)
}

function hexToRgb(h) {
  const v = parseInt(h.slice(1), 16)
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255]
}

// Elevation → colour ramps per biome. Water is added separately by hydrology.
const RAMPS = {
  flood: [
    [0.0, [70, 104, 66]], [0.32, [96, 132, 70]], [0.55, [64, 108, 58]],
    [0.75, [128, 128, 84]], [0.9, [150, 142, 104]], [1.0, [176, 168, 132]],
  ],
  landslide: [
    [0.0, [44, 92, 60]], [0.3, [30, 84, 44]], [0.52, [46, 104, 50]],
    [0.7, [96, 104, 78]], [0.84, [150, 138, 116]], [0.94, [206, 210, 214]], [1.0, [240, 244, 250]],
  ],
  terrain: [
    [0.0, [112, 96, 76]], [0.28, [150, 132, 104]], [0.5, [178, 160, 130]],
    [0.68, [156, 150, 150]], [0.82, [198, 200, 206]], [0.92, [226, 230, 236]], [1.0, [244, 247, 251]],
  ],
}

function ramp(stops, t) {
  t = clamp(t, 0, 1)
  for (let i = 1; i < stops.length; i++) {
    if (t <= stops[i][0]) {
      const a = stops[i - 1]
      const b = stops[i]
      const k = (t - a[0]) / ((b[0] - a[0]) || 1)
      return [mix(a[1][0], b[1][0], k), mix(a[1][1], b[1][1], k), mix(a[1][2], b[1][2], k)]
    }
  }
  const last = stops[stops.length - 1][1]
  return [last[0], last[1], last[2]]
}

// A meandering hydrology path (river or coastline) in the given pixel space.
function riverPath(w, h, seed, coastal) {
  const rnd = mulberry32(seed + 7)
  const pts = []
  const steps = 22
  for (let i = 0; i <= steps; i++) {
    if (coastal) {
      const x = w * (0.58 + Math.sin(i * 0.5 + seed) * 0.1) + (rnd() - 0.5) * w * 0.06
      pts.push([x, (h / steps) * i])
    } else {
      const x = (w / steps) * i
      const y = h * (0.46 + Math.sin(i * 0.6 + seed) * 0.22 + Math.sin(i * 1.7 + seed) * 0.05) + (rnd() - 0.5) * h * 0.04
      pts.push([x, y])
    }
  }
  return pts
}

function strokeSmooth(ctx, pts, width, style) {
  if (pts.length < 2) return
  ctx.beginPath()
  ctx.moveTo(pts[0][0], pts[0][1])
  for (let i = 1; i < pts.length - 1; i++) {
    const xc = (pts[i][0] + pts[i + 1][0]) / 2
    const yc = (pts[i][1] + pts[i + 1][1]) / 2
    ctx.quadraticCurveTo(pts[i][0], pts[i][1], xc, yc)
  }
  ctx.lineTo(pts[pts.length - 1][0], pts[pts.length - 1][1])
  ctx.lineWidth = width
  ctx.strokeStyle = style
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  ctx.stroke()
}

// Render a soft "wetness" mask (0..1) — white where water is, blurred banks.
function buildHydro(rw, rh, scene, coastal, blur) {
  const cv = document.createElement('canvas')
  cv.width = rw
  cv.height = rh
  const c = cv.getContext('2d')
  c.fillStyle = '#000'
  c.fillRect(0, 0, rw, rh)
  c.filter = `blur(${blur}px)`

  const main = riverPath(rw, rh, scene.seed, coastal)
  if (coastal) {
    // sea body to the right of the coastline
    c.beginPath()
    c.moveTo(main[0][0], 0)
    main.forEach((p) => c.lineTo(p[0], p[1]))
    c.lineTo(rw, rh)
    c.lineTo(rw, 0)
    c.closePath()
    c.fillStyle = '#fff'
    c.fill()
    strokeSmooth(c, main, blur * 2, 'rgba(255,255,255,0.6)')
  } else {
    const wide = scene.hazardKind === 'flood'
    const base = wide ? rw * 0.03 : scene.hazardKind === 'terrain' ? rw * 0.008 : rw * 0.016
    strokeSmooth(c, main, base, '#fff')
    if (wide) {
      // braided secondary channel (island)
      const alt = main.map(([x, y], i) => [x, y - rh * 0.09 * Math.sin(i * 0.5)])
      strokeSmooth(c, alt, base * 0.55, 'rgba(255,255,255,0.85)')
    }
    if (scene.hazardKind !== 'terrain') {
      // a tributary joining the main stem
      const trib = []
      for (let i = 0; i <= 10; i++) {
        trib.push([rw * (0.62 + i * 0.008), rh * (0.05 + i * 0.04)])
      }
      strokeSmooth(c, trib, base * 0.5, '#fff')
    }
  }
  c.filter = 'none'
  return c.getImageData(0, 0, rw, rh).data
}

// Build a coarse scalar field sampled from `fn`, plus a bilinear sampler.
function buildField(dw, dh, step, fn) {
  const gw = Math.ceil(dw / step) + 1
  const gh = Math.ceil(dh / step) + 1
  const grid = new Float32Array(gw * gh)
  for (let gy = 0; gy < gh; gy++) {
    for (let gx = 0; gx < gw; gx++) {
      grid[gy * gw + gx] = fn((gx * step) / dw, (gy * step) / dh)
    }
  }
  const sample = (px, py) => {
    const fx = px / step
    const fy = py / step
    const x0 = Math.min(gw - 1, Math.max(0, Math.floor(fx)))
    const y0 = Math.min(gh - 1, Math.max(0, Math.floor(fy)))
    const x1 = Math.min(gw - 1, x0 + 1)
    const y1 = Math.min(gh - 1, y0 + 1)
    const tx = fx - Math.floor(fx)
    const ty = fy - Math.floor(fy)
    const a = mix(grid[y0 * gw + x0], grid[y0 * gw + x1], tx)
    const b = mix(grid[y1 * gw + x0], grid[y1 * gw + x1], tx)
    return mix(a, b, ty)
  }
  return sample
}

// Crisp vector road network drawn on top of the raster base.
function drawRoads(ctx, w, h, seed) {
  const rnd = mulberry32(seed + 12)
  const roads = []
  const n = 2 + Math.floor(rnd() * 2)
  for (let r = 0; r < n; r++) {
    const horiz = rnd() > 0.5
    const pts = []
    const off = 0.2 + rnd() * 0.6
    for (let i = 0; i <= 10; i++) {
      const t = i / 10
      if (horiz) pts.push([w * t, h * (off + Math.sin(t * 4 + r) * 0.08)])
      else pts.push([w * (off + Math.sin(t * 4 + r) * 0.08), h * t])
    }
    roads.push(pts)
  }
  ctx.save()
  roads.forEach((pts) => strokeSmooth(ctx, pts, 3, 'rgba(20,26,34,0.5)'))
  roads.forEach((pts) => strokeSmooth(ctx, pts, 1.3, 'rgba(224,210,178,0.75)'))
  ctx.restore()
}

// Irregular agricultural parcels for cropland floodplains.
function drawFields(ctx, w, h, seed) {
  const rnd = mulberry32(seed + 20)
  ctx.save()
  const cell = w * 0.055
  for (let gx = 0; gx < w; gx += cell) {
    for (let gy = h * 0.1; gy < h * 0.92; gy += cell) {
      if (rnd() > 0.62) continue
      const pad = cell * (0.08 + rnd() * 0.12)
      const g = 0.5 + rnd() * 0.5
      ctx.fillStyle = `rgba(${Math.round(90 * g + 40)},${Math.round(120 * g + 30)},${Math.round(50 * g + 20)},0.16)`
      ctx.fillRect(gx + pad, gy + pad, cell - pad * 2, cell - pad * 2)
    }
  }
  ctx.globalAlpha = 0.22
  ctx.strokeStyle = 'rgba(210,220,190,0.5)'
  ctx.lineWidth = 0.6
  for (let gx = 0; gx <= w; gx += cell) {
    ctx.beginPath(); ctx.moveTo(gx, h * 0.1); ctx.lineTo(gx, h * 0.92); ctx.stroke()
  }
  ctx.restore()
}

function drawUrban(ctx, w, h, seed) {
  const rnd = mulberry32(seed + 3)
  ctx.save()
  ctx.globalAlpha = 0.55
  const cell = w * 0.032
  for (let gx = w * 0.05; gx < w * 0.46; gx += cell) {
    for (let gy = h * 0.12; gy < h * 0.9; gy += cell) {
      if (rnd() > 0.5) continue
      ctx.fillStyle = rnd() > 0.5 ? 'rgba(190,176,140,0.9)' : 'rgba(150,140,120,0.9)'
      const pad = cell * 0.2
      ctx.fillRect(gx + pad, gy + pad, cell - pad * 2, cell - pad * 2)
    }
  }
  ctx.restore()
}

export function renderScene(canvas, scene, layer = 'clear') {
  if (!canvas || !scene) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const rect = canvas.getBoundingClientRect()
  const w = Math.max(60, rect.width)
  const h = Math.max(48, rect.height)
  canvas.width = Math.round(w * dpr)
  canvas.height = Math.round(h * dpr)
  const ctx = canvas.getContext('2d')

  // Raster the base at a capped resolution (decoupled from display size) and
  // blit it up — keeps the heavy per-pixel pass cheap and smooth on any screen.
  const CAP = 760
  let dw = canvas.width
  let dh = canvas.height
  if (dw > CAP) {
    dh = Math.round(dh * (CAP / dw))
    dw = CAP
  }

  const coastal = /coast/i.test(scene.name)
  const nTerr = makeNoise(scene.seed)
  const nWx = makeNoise(scene.seed + 101)
  const nWy = makeNoise(scene.seed + 211)
  const scale = 3.0
  const stops = RAMPS[scene.hazardKind] || RAMPS.landslide

  // Heightfield (domain-warped fBm) sampled on a coarse grid for speed.
  const step = 2
  const heightAt = buildField(dw, dh, step, (u, v) => {
    const wx = fbm(nWx, u * 2, v * 2, 3) - 0.5
    const wy = fbm(nWy, u * 2, v * 2, 3) - 0.5
    let e = fbm(nTerr, (u + wx * 0.45) * scale, (v + wy * 0.45) * scale, 5)
    if (scene.hazardKind === 'flood') e = e * 0.72 + 0.06
    else if (scene.hazardKind === 'terrain') e = Math.pow(clamp(e, 0, 1), 0.9) * 1.04
    else e = Math.pow(clamp(e, 0, 1), 1.05) * 1.05
    return clamp(e, 0, 1)
  })

  const wet = buildHydro(dw, dh, scene, coastal, Math.max(1, dw / 480))

  // Optional overlay fields. Build each noise generator ONCE, then sample it —
  // never inside the per-cell lambda.
  const cloudy = layer === 'cloudy'
  const nCloud = cloudy ? makeNoise(scene.seed + 71) : null
  const cloudAt = cloudy
    ? buildField(dw, dh, step, (u, v) => fbm(nCloud, u * 3.2, v * 3.2, 5))
    : null
  const nConf = layer === 'confidence' ? makeNoise(scene.seed + 91) : null
  const confAt = layer === 'confidence'
    ? buildField(dw, dh, step, (u, v) => fbm(nConf, u * 2.6, v * 2.6, 4))
    : null

  // Land-cover class bands, sized by their listed percentages.
  let bands = null
  if (layer === 'landcover') {
    bands = []
    let acc = 0
    scene.analysis.landcover.forEach((c) => {
      acc += c.pct / 100
      bands.push({ t: acc, rgb: hexToRgb(c.color) })
    })
  }

  const frac = scene.cloudCover / 100
  const baseConf = scene.reconstruction.confidence / 100
  const floodLevel = 0.16 + (scene.analysis.flooded / 100) * 0.5
  // seed a "cloud gap" the reconstruction had to fill (lower confidence there)
  const gapX = mulberry32(scene.seed + 5)() * dw
  const gapY = mulberry32(scene.seed + 6)() * dh
  const gapR2 = (dw * 0.42) * (dw * 0.42)

  const img = ctx.createImageData(dw, dh)
  const px = img.data

  for (let y = 0; y < dh; y++) {
    for (let x = 0; x < dw; x++) {
      const i = (y * dw + x) * 4
      const e = heightAt(x, y)

      // hillshade from local slope (light from upper-left)
      const ex = heightAt(x + step, y) - heightAt(x - step, y)
      const ey = heightAt(x, y + step) - heightAt(x, y - step)
      const shade = clamp(1 - (ex + ey) * 6.5, 0.55, 1.55)

      const land = ramp(stops, e)
      let r = land[0] * shade
      let g = land[1] * shade
      let b = land[2] * shade

      // hydrology: blend to water, deeper where lower
      const w0 = wet[i] / 255
      if (w0 > 0.04) {
        const depth = clamp(1 - e * 1.4, 0.15, 1)
        const wr = mix(64, 12, depth)
        const wg = mix(140, 74, depth)
        const wb = mix(168, 104, depth)
        const k = ss(0.04, 0.5, w0)
        r = mix(r, wr, k)
        g = mix(g, wg, k)
        b = mix(b, wb, k)
      }

      if (layer === 'flood') {
        const flooded = e < floodLevel ? ss(floodLevel, floodLevel - 0.14, e) : 0
        const fk = Math.max(flooded, ss(0.15, 0.55, w0))
        if (fk > 0) {
          r = mix(r, 46 * shade, fk * 0.72)
          g = mix(g, 150 * shade, fk * 0.72)
          b = mix(b, 210 * shade, fk * 0.72)
        }
      } else if (layer === 'landcover') {
        let rgb = bands[bands.length - 1].rgb
        for (let k = 0; k < bands.length; k++) {
          if (e <= bands[k].t) { rgb = bands[k].rgb; break }
        }
        const sh = 0.72 + shade * 0.32
        r = mix(r, rgb[0] * sh, 0.62)
        g = mix(g, rgb[1] * sh, 0.62)
        b = mix(b, rgb[2] * sh, 0.62)
      } else if (layer === 'confidence') {
        const dx = x - gapX
        const dy = y - gapY
        const gap = ss(gapR2, 0, dx * dx + dy * dy)
        const conf = clamp(baseConf + (confAt(x, y) - 0.5) * 0.28 - gap * 0.32, 0, 1)
        let cr
        let cg
        let cb
        if (conf > 0.85) { cr = 34; cg = 197; cb = 94 }
        else if (conf > 0.7) { cr = 234; cg = 179; cb = 8 }
        else { cr = 239; cg = 68; cb = 68 }
        const sh = 0.7 + shade * 0.3
        r = mix(r * 0.5, cr * sh, 0.72)
        g = mix(g * 0.5, cg * sh, 0.72)
        b = mix(b * 0.5, cb * sh, 0.72)
      }

      // fine sensor speckle
      const sp = (((x * 13 + y * 7) % 11) - 5) * 0.8
      r += sp; g += sp; b += sp

      if (cloudy) {
        const d = cloudAt(x, y)
        const t0 = 0.62 - frac * 0.4
        const c = Math.min(1, ss(t0, t0 + 0.34, d) * (0.8 + frac * 0.35))
        // soft ground shadow just up-left of dense cloud
        const shd = ss(t0 + 0.05, t0 + 0.3, cloudAt(x - step * 2, y - step * 2)) * 0.18
        r *= 1 - shd; g *= 1 - shd; b *= 1 - shd
        r = mix(r, 246, c); g = mix(g, 249, c); b = mix(b, 252, c)
        const haze = frac * 0.14
        r = mix(r, 226, haze); g = mix(g, 234, haze); b = mix(b, 244, haze)
      }

      px[i] = clamp(r, 0, 255)
      px[i + 1] = clamp(g, 0, 255)
      px[i + 2] = clamp(b, 0, 255)
      px[i + 3] = 255
    }
  }

  // blit the capped raster up to the full-resolution canvas
  const off = document.createElement('canvas')
  off.width = dw
  off.height = dh
  off.getContext('2d').putImageData(img, 0, 0)
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  ctx.imageSmoothingEnabled = true
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(off, 0, 0, canvas.width, canvas.height)

  // crisp vector detail in logical space
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  if (!cloudy && layer !== 'landcover' && layer !== 'confidence') {
    if (scene.hazardKind === 'flood' && !coastal) drawFields(ctx, w, h, scene.seed)
    if (coastal) drawUrban(ctx, w, h, scene.seed)
    drawRoads(ctx, w, h, scene.seed)
  } else if (layer === 'flood') {
    drawRoads(ctx, w, h, scene.seed)
  }
}
