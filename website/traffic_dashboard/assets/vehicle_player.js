// Vehicle animation on the basemap, for the Simulation Replay page.
//
// Plays the files written by tools/build_animation.py (public/animations/<id>/: meta.json, network.json,
// chunk_NNNN.bin) entirely in the browser: MapLibre draws the offline OpenStreetMap basemap (CFG.basemap, files
// served by the website from /vendor/basemap/), deck.gl draws the lanes and one rectangle per vehicle on top,
// optionally interpolated between samples, and the place / road names. Nothing is fetched from the internet.
// One side = single run; two sides = Case 1 above, Case 2 below, one clock, one camera.
/* global maplibregl, deck, CFG */
;(function () {
  'use strict'

  const SPEEDS = [1, 2, 5, 10, 30, 60]
  const SPEED_BANDS = [
    { max: 0.2, color: [239, 68, 68], label: 'Stopped / crawling' },
    { max: 0.45, color: [249, 115, 22], label: 'Heavy' },
    { max: 0.7, color: [250, 204, 21], label: 'Slow' },
    { max: 0.88, color: [163, 230, 53], label: 'Moderate' },
    { max: Infinity, color: [45, 212, 191], label: 'Free flow' },
  ]
  const GLASS = { car: [0.24, 0.44], other: [0.24, 0.44], bus: [0.02, 0.1], truck: [0.2, 0.26], trailer: [0.13, 0.17], moto: null }
  const ROAD_SPAN_M = 450
  // The iframe is a srcdoc document: relative URLs resolve against the dashboard page (document.baseURI), but
  // MapLibre loads GeoJSON in a worker, so give it absolute ones.
  const absUrl = (u) => new URL(u, document.baseURI).href
  const STYLE = CFG.basemap
    ? {
        ...CFG.basemap.style,
        sources: Object.fromEntries(
          Object.entries(CFG.basemap.style.sources).map(([k, v]) => [k, { ...v, data: absUrl(v.data) }]),
        ),
      }
    : { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': CFG.dark ? '#0d1015' : '#eef1f5' } }] }

  // Place and road names (deck.gl text uses the page's bundled fonts; MapLibre text would need a glyph server).
  function labelLayers(prefix) {
    if (!CFG.basemap) return []
    return CFG.basemap.labels.map(
      (spec) =>
        new deck.TextLayer({
          ...spec,
          id: `${prefix}-${spec.id}`,
          data: absUrl(spec.data),
          getPosition: (d) => d.p,
          getText: (d) => d.t,
          getAngle: (d) => d.a,
          getCollisionPriority: (d) => d.r,
          extensions: [new deck.CollisionFilterExtension()],
          collisionGroup: 'basemap',
          // treat every name as 1.6x its size when testing overlaps, so names keep some space between them
          collisionTestProps: { sizeScale: 1.6 },
        }),
    )
  }

  const eventName = (type) => (CFG.eventNames || {})[type] || 'Traffic event'
  // basemap names on/off (sidebar "Map names" sets the start state, the "Names" button toggles live)
  let showNames = CFG.showNames !== false

  const $ = (id) => document.getElementById(id)
  const fmtClock = (s) => {
    s = Math.max(0, Math.floor(s))
    const h = Math.floor(s / 3600)
    const m = String(Math.floor((s % 3600) / 60)).padStart(2, '0')
    const ss = String(s % 60).padStart(2, '0')
    return h > 0 ? `${h}:${m}:${ss}` : `${m}:${ss}`
  }
  const nf = new Intl.NumberFormat('en-US')

  function fail(msg) {
    $('loading').textContent = msg
    $('loading').classList.add('error')
    $('loading').style.display = 'flex'
  }

  // ------------------------------------------------------------------ data
  async function fetchJson(url) {
    const res = await fetch(url, { cache: 'no-cache' })
    if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`)
    if ((res.headers.get('content-type') || '').includes('text/html')) throw new Error(`${url}: not found`)
    return res.json()
  }

  async function gunzipIfNeeded(buf) {
    const head = new Uint8Array(buf, 0, 2)
    if (head[0] !== 0x1f || head[1] !== 0x8b) return buf
    const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))
    return new Response(stream).arrayBuffer()
  }

  function parseChunk(buf) {
    const view = new DataView(buf)
    const magic = String.fromCharCode(view.getUint8(0), view.getUint8(1), view.getUint8(2), view.getUint8(3))
    if (magic === 'VFR2') return parsePathChunk(buf, view)
    if (magic !== 'VFR1') throw new Error('unknown chunk format')
    const first = view.getUint32(4, true)
    const nFrames = view.getUint32(8, true)
    const offsets = new Uint32Array(buf, 12, nFrames + 1)
    const n = offsets[nFrames]
    let p = 12 + 4 * (nFrames + 1)
    const vid = new Uint32Array(buf, p, n)
    p += 4 * n
    const x = new Float32Array(buf, p, n)
    p += 4 * n
    const y = new Float32Array(buf, p, n)
    p += 4 * n
    const angRaw = new Uint16Array(buf, p, n)
    p += 2 * n
    const speed = new Uint8Array(buf, p, n)
    const angle = new Float32Array(n)
    for (let i = 0; i < n; i++) angle[i] = (angRaw[i] * 360) / 65536
    const frames = []
    for (let f = 0; f < nFrames; f++) {
      const a = offsets[f]
      const b = offsets[f + 1]
      frames.push({ vid: vid.subarray(a, b), x: x.subarray(a, b), y: y.subarray(a, b), angle: angle.subarray(a, b), speed: speed.subarray(a, b) })
    }
    return { first, frames }
  }

  /** VFR2: every vehicle has a path and records say how far along it the front bumper is (build_animation.py). */
  function parsePathChunk(buf, view) {
    const [first, nFrames, nVeh, nPts] = [4, 8, 12, 16].map((o) => view.getUint32(o, true))
    let p = 20
    const take = (Type, n) => {
      const arr = new Type(buf, p, n)
      p += n * Type.BYTES_PER_ELEMENT
      return arr
    }
    const veh = take(Uint32Array, nVeh)
    const start = take(Uint32Array, nVeh + 1)
    const base = take(Float32Array, nVeh)
    const tIn = take(Float32Array, nVeh)
    const tOut = take(Float32Array, nVeh)
    const xy = take(Float32Array, 2 * nPts)
    const offsets = take(Uint32Array, nFrames + 1)
    const n = offsets[nFrames]
    const vid = take(Uint32Array, n)
    const s = take(Float32Array, n)
    const v = take(Uint16Array, n)
    const cum = new Float64Array(nPts)
    for (let i = 0; i < nVeh; i++) {
      cum[start[i]] = base[i]
      for (let k = start[i] + 1; k < start[i + 1]; k++) {
        cum[k] = cum[k - 1] + Math.hypot(xy[2 * k] - xy[2 * k - 2], xy[2 * k + 1] - xy[2 * k - 1])
      }
    }
    const paths = { veh, start, tIn, tOut, xy, cum }
    const frames = []
    for (let f = 0; f < nFrames; f++) {
      const a = offsets[f]
      const b = offsets[f + 1]
      frames.push({ paths, vid: vid.subarray(a, b), s: s.subarray(a, b), v: v.subarray(a, b) })
    }
    return { first, frames }
  }

  /** Point at distance s on path i; out = [x, y, unit direction x, y]. */
  function pointOnPath({ start, xy, cum }, i, s, out) {
    let lo = start[i]
    let hi = start[i + 1] - 1
    if (hi <= lo) {
      out[0] = xy[2 * lo]
      out[1] = xy[2 * lo + 1]
      return
    }
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1
      if (cum[mid] <= s) lo = mid
      else hi = mid
    }
    const len = cum[hi] - cum[lo] || 1
    const f = Math.min(1, Math.max(0, (s - cum[lo]) / len))
    const dx = xy[2 * hi] - xy[2 * lo]
    const dy = xy[2 * hi + 1] - xy[2 * lo + 1]
    out[0] = xy[2 * lo] + dx * f
    out[1] = xy[2 * lo + 1] + dy * f
    out[2] = dx / len
    out[3] = dy / len
  }

  /** Distance travelled at fraction u of an interval of h seconds: cubic through both samples and speeds that never
   *  runs backwards (slopes limited to three times the mean speed, Fritsch-Carlson). */
  function travel(s0, s1, v0, v1, h, u) {
    const d = s1 - s0
    if (d <= 0 || h <= 0) return s0
    const m0 = Math.min(v0 * h, 3 * d)
    const m1 = Math.min(v1 * h, 3 * d)
    const u2 = u * u
    const u3 = u2 * u
    return s0 + d * (3 * u2 - 2 * u3) + m0 * (u3 - 2 * u2 + u) + m1 * (u3 - u2)
  }

  /** Loads chunks on demand and keeps only a few in memory, so a one-hour run never sits in memory at once. */
  class ChunkStore {
    constructor(base, meta, limit = 6) {
      this.base = base
      this.meta = meta
      this.limit = limit
      this.pending = new Map()
      this.loaded = new Map()
      this.error = null
    }
    frame(i) {
      if (i < 0 || i >= this.meta.frames) return null
      const ci = Math.floor(i / this.meta.chunkFrames)
      const chunk = this.loaded.get(ci)
      if (!chunk) {
        this.request(ci)
        return null
      }
      this.loaded.delete(ci)
      this.loaded.set(ci, chunk)
      return chunk.frames[i - chunk.first] || null
    }
    prefetch(i, ahead = 2) {
      const ci = Math.floor(i / this.meta.chunkFrames)
      for (let k = 0; k <= ahead; k++) this.request(ci + k)
    }
    request(ci) {
      const info = this.meta.chunks[ci]
      if (!info || this.pending.has(ci) || this.loaded.has(ci)) return
      const p = fetch(`${this.base}/${info.file}`)
        .then((r) => {
          if (!r.ok) throw new Error(`${info.file}: HTTP ${r.status}`)
          return r.arrayBuffer()
        })
        .then(gunzipIfNeeded)
        .then((buf) => {
          this.loaded.set(ci, parseChunk(buf))
          while (this.loaded.size > this.limit) this.loaded.delete(this.loaded.keys().next().value)
        })
        .catch((e) => {
          this.error = String(e.message || e)
        })
        .finally(() => this.pending.delete(ci))
      this.pending.set(ci, p)
    }
  }

  // ------------------------------------------------------------------ geometry
  /** Local animation metres (relative to network.json origin) -> [lon, lat], through the affine fit from Python. */
  function makeProject(origin) {
    const [a, b, c, d, e, f] = CFG.affine
    const ox = origin[0] - CFG.center[0]
    const oy = origin[1] - CFG.center[1]
    return (x, y) => {
      const u = x + ox
      const v = y + oy
      return [a * u + b * v + c, d * u + e * v + f]
    }
  }

  function bandOf(kmh, limit) {
    const r = kmh / (limit > 0 ? limit : 50)
    for (let i = 0; i < SPEED_BANDS.length; i++) if (r < SPEED_BANDS[i].max) return i
    return SPEED_BANDS.length - 1
  }

  function staticLayers(side, prefix) {
    const { net, project } = side
    const toPath = (pts) => {
      const out = []
      for (let i = 0; i < pts.length; i += 2) out.push(project(pts[i], pts[i + 1]))
      return out
    }
    const lanes = net.lanes.map((l) => ({ path: toPath(l.pts), width: l.width }))
    const junctions = net.junctions.filter((j) => j.length >= 6).map((j) => toPath(j))
    const solid = net.markings.filter((m) => m.kind === 'solid').map((m) => toPath(m.pts))
    const dashed = net.markings.filter((m) => m.kind === 'dashed').map((m) => toPath(m.pts))
    const asphalt = [42, 47, 55, 235]
    const mark = [226, 232, 240, 225]
    return (zoom) => [
      new deck.SolidPolygonLayer({ id: `${prefix}-junctions`, data: junctions, getPolygon: (d) => d, getFillColor: asphalt }),
      new deck.PathLayer({
        id: `${prefix}-lanes`,
        data: lanes,
        getPath: (d) => d.path,
        getWidth: (d) => d.width + 0.08,
        widthUnits: 'meters',
        widthMinPixels: 1.5,
        jointRounded: true,
        getColor: asphalt,
      }),
      new deck.PathLayer({
        id: `${prefix}-edge-lines`,
        data: solid,
        getPath: (d) => d,
        getWidth: 0.18,
        widthUnits: 'meters',
        widthMinPixels: 1,
        getColor: mark,
        visible: zoom >= 15,
      }),
      new deck.PathLayer({
        id: `${prefix}-lane-lines`,
        data: dashed,
        getPath: (d) => d,
        getWidth: 0.15,
        widthUnits: 'meters',
        widthMinPixels: 1,
        getColor: mark,
        getDashArray: [20, 40],
        dashJustified: false,
        extensions: [new deck.PathStyleExtension({ dash: true })],
        visible: zoom >= 16.5,
      }),
    ]
  }

  /** Vehicle rectangles of one side at time t, plus live stats. */
  function vehicleLayers(side, prefix, t, zoom, bounds, pickable) {
    const { meta, store, project, limit } = side
    const stats = { vehicles: 0, meanSpeed: 0, stopped: 0, buffering: false, inRange: false }
    const f = (t - meta.t0) / meta.dt
    if (f < 0 || f > meta.frames - 1) return { layers: [], stats }
    stats.inRange = true
    const i = Math.min(meta.frames - 1, Math.max(0, Math.floor(f)))
    const a = store.frame(i)
    const interpolate = CFG.interpolate && i + 1 < meta.frames
    const b = interpolate ? store.frame(i + 1) : null
    store.prefetch(i)
    if (!a || (!b && interpolate)) stats.buffering = true
    if (!a) return { layers: [], stats }
    const frac = Math.min(1, Math.max(0, f - i))

    // metres per CSS pixel at this zoom (512 px tiles); vehicles stay at least ~3 x 2 px when zoomed out
    const mpp = (40075016.686 * Math.cos((CFG.lat0 * Math.PI) / 180)) / (512 * Math.pow(2, zoom))
    const minLen = 3.2 * mpp
    const minWid = 1.8 * mpp
    const showGlass = zoom >= 18.2
    const [w0, s0, e0, n0] = bounds

    const bodies = []
    const glass = []
    let speedSum = 0
    let j = 0
    let pi = 0
    const paths = a.paths
    const at = [0, 0, 0, 1]
    const tail = [0, 0, 0, 1]
    const ta = meta.t0 + i * meta.dt
    const n = a.vid.length
    const bn = b ? b.vid.length : 0
    for (let k = 0; k < n; k++) {
      const v = a.vid[k]
      let x, y, ang, spd
      if (paths) {
        while (paths.veh[pi] !== v) pi++
        const tIn = paths.tIn[pi]
        const tOut = paths.tOut[pi]
        const now = interpolate ? t : ta
        if (now < tIn || now > tOut || (now === tOut && tOut < meta.t0 + (meta.frames - 1) * meta.dt)) continue
        let s = a.s[k]
        spd = a.v[k] / 100
        if (b) {
          while (j < bn && b.vid[j] < v) j++
          if (j < bn && b.vid[j] === v) {
            const from = Math.max(ta, tIn)
            const h = Math.min(ta + meta.dt, tOut) - from
            const u = h > 0 ? Math.min(1, Math.max(0, (t - from) / h)) : 0
            const v1 = b.v[j] / 100
            s = travel(s, b.s[j], spd, v1, h, u)
            spd += (v1 - spd) * u
          }
        }
        spd *= 3.6
        pointOnPath(paths, pi, s, at)
        x = at[0]
        y = at[1]
        // both bumpers are on the path, so long vehicles turn with the road
        const real = (meta.types[meta.vehicleType[v]] || {}).length || 4.5
        pointOnPath(paths, pi, s - real, tail)
        const hx = x - tail[0]
        const hy = y - tail[1]
        ang = (Math.hypot(hx, hy) > 0.5 * real ? Math.atan2(hx, hy) : Math.atan2(at[2], at[3])) * (180 / Math.PI)
      } else {
        x = a.x[k]
        y = a.y[k]
        ang = a.angle[k]
        spd = a.speed[k]
      }
      if (b && !paths) {
        while (j < bn && b.vid[j] < v) j++
        if (j < bn && b.vid[j] === v) {
          const dx = b.x[j] - x
          const dy = b.y[j] - y
          if (dx * dx + dy * dy > 1) {
            const move = (Math.atan2(dx, dy) * 180) / Math.PI
            const d = ((move - ang + 540) % 360) - 180
            if (Math.abs(d) < 60) ang += d
          } else {
            ang += ((((b.angle[j] - ang + 540) % 360) - 180) * frac)
          }
          x += dx * frac
          y += dy * frac
          spd += (b.speed[j] - spd) * frac
        }
      }
      stats.vehicles++
      speedSum += spd
      if (spd < 10) stats.stopped++

      const front = project(x, y)
      if (front[0] < w0 || front[0] > e0 || front[1] < s0 || front[1] > n0) continue
      const ti = meta.vehicleType[v]
      const type = meta.types[ti] || {}
      const len = Math.max(type.length || 4.5, minLen)
      const wid = Math.max(type.width || 1.8, minWid)
      const rad = (ang * Math.PI) / 180
      const hx = Math.sin(rad)
      const hy = Math.cos(rad)
      const nx = -hy * (wid / 2)
      const ny = hx * (wid / 2)
      const rx = x - hx * len // (x, y) is the front bumper, as in SUMO
      const ry = y - hy * len
      bodies.push({
        p: [project(x + nx, y + ny), project(x - nx, y - ny), project(rx - nx, ry - ny), project(rx + nx, ry + ny)],
        c: SPEED_BANDS[bandOf(spd, limit)].color,
        v,
        s: spd,
      })
      const g = showGlass ? GLASS[type.cls || 'other'] : null
      if (g) {
        const f0 = g[0] * len
        const f1 = g[1] * len
        const gx = nx * 0.82
        const gy = ny * 0.82
        const ax = x - hx * f0
        const ay = y - hy * f0
        const bx = x - hx * f1
        const by = y - hy * f1
        glass.push([project(ax + gx, ay + gy), project(ax - gx, ay - gy), project(bx - gx, by - gy), project(bx + gx, by + gy)])
      }
    }
    stats.meanSpeed = stats.vehicles ? speedSum / stats.vehicles : 0

    const layers = [
      new deck.SolidPolygonLayer({
        id: `${prefix}-vehicles`,
        data: bodies,
        getPolygon: (d) => d.p,
        getFillColor: (d) => d.c,
        pickable,
        autoHighlight: pickable,
        highlightColor: [255, 255, 255, 120],
      }),
    ]
    if (glass.length) {
      layers.push(new deck.SolidPolygonLayer({ id: `${prefix}-glass`, data: glass, getPolygon: (d) => d, getFillColor: [8, 10, 14, 140] }))
    }

    // events (e.g. the sudden braking of scenario 1.7): pulsing ring for 40 s. Events are placed at the middle of
    // their road segment, so several at one place become one marker with one label ("Sudden braking ×3").
    const ev = meta.events.filter((e) => t >= e.t && t - e.t < 40)
    if (ev.length) {
      const pulse = (t * 1.5) % 1
      const groups = new Map()
      for (const e of ev) {
        const key = `${Math.round(e.x)},${Math.round(e.y)}`
        let g = groups.get(key)
        if (!g) groups.set(key, (g = { pos: project(e.x, e.y), age: 1, counts: new Map() }))
        g.age = Math.min(g.age, (t - e.t) / 40)
        const name = eventName(e.type)
        g.counts.set(name, (g.counts.get(name) || 0) + 1)
      }
      const pts = [...groups.values()].map((g) => ({
        pos: g.pos,
        age: g.age,
        label: [...g.counts].map(([name, n]) => (n > 1 ? `${name} \u00d7${n}` : name)).join(' \u00b7 '),
      }))
      // one label per screen area: newest first; a label that would cover one already placed is left out
      // (its ring still shows)
      const world = 512 * Math.pow(2, zoom)
      const toPx = ([lon, lat]) => {
        const s = Math.sin((lat * Math.PI) / 180)
        return [((lon + 180) / 360) * world, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * world]
      }
      const boxes = []
      const labelled = pts
        .slice()
        .sort((a, b) => a.age - b.age)
        .filter((d) => {
          const [x, y] = toPx(d.pos)
          const box = [x + 14, y - 30, x + 14 + d.label.length * 7 + 20, y - 6]
          if (boxes.some((o) => box[0] < o[2] && box[2] > o[0] && box[1] < o[3] && box[3] > o[1])) return false
          boxes.push(box)
          return true
        })
      layers.push(
        new deck.ScatterplotLayer({
          id: `${prefix}-event-ring`,
          data: pts,
          getPosition: (d) => d.pos,
          radiusUnits: 'pixels',
          getRadius: 10 + pulse * 18,
          stroked: true,
          filled: false,
          lineWidthUnits: 'pixels',
          getLineWidth: 2,
          getLineColor: (d) => [248, 113, 113, Math.round(230 * (1 - d.age))],
          updateTriggers: { getLineColor: t },
        }),
        new deck.ScatterplotLayer({
          id: `${prefix}-event-dot`,
          data: pts,
          getPosition: (d) => d.pos,
          radiusUnits: 'pixels',
          getRadius: 4,
          getFillColor: [248, 113, 113, 240],
        }),
        new deck.TextLayer({
          id: `${prefix}-event-label`,
          data: labelled,
          getPosition: (d) => d.pos,
          getText: (d) => d.label,
          getSize: 12,
          getColor: [254, 202, 202, 255],
          getPixelOffset: [14, -18],
          getTextAnchor: 'start',
          fontFamily: '"Plus Jakarta Sans", system-ui, sans-serif',
          fontWeight: 600,
          characterSet: 'auto',
          background: true,
          getBackgroundColor: [15, 23, 42, 220],
          backgroundPadding: [7, 4],
        }),
      )
    }
    return { layers, stats }
  }

  // ------------------------------------------------------------------ UI
  function buildUi(sides) {
    const compare = sides.length > 1
    document.body.classList.toggle('compare', compare)
    const panes = $('panes')
    sides.forEach((s, k) => {
      if (k > 0) panes.insertAdjacentHTML('beforeend', '<div class="divider"></div>')
      panes.insertAdjacentHTML(
        'beforeend',
        `<div class="pane"><div class="map" id="map${k}"></div>
          <div class="chips">${compare ? `<span class="role role-${k}">CASE ${k + 1}</span>` : ''}
            <span class="title"></span></div>
          <div class="stats" id="stats${k}">
            <div><b>0</b><span>Vehicles</span></div><div><b>0</b><span>Mean km/h</span></div><div><b>0</b><span>Stopped</span></div>
          </div></div>`,
      )
      const m = s.meta.scenario
      panes.querySelectorAll('.pane')[k].querySelector('.title').textContent =
        s.label || (m.code ? `${m.code} · ` : '') + (m.name || s.meta.title)
    })
    $('delta').style.display = compare ? '' : 'none'
    $('speeds').innerHTML = SPEEDS.map((v) => `<button type="button" data-speed="${v}">${v}×</button>`).join('')
    const limit = sides[0].limit
    let lo = 0
    $('legend').innerHTML = SPEED_BANDS.map((b) => {
      const hi = Number.isFinite(b.max) ? Math.round(b.max * limit) : null
      const range = hi === null ? `> ${lo}` : `${lo}–${hi}`
      lo = hi ?? lo
      return `<li><i style="background:rgb(${b.color})"></i>${b.label} <em>${range} km/h</em></li>`
    }).join('')
  }

  function setStats(k, s) {
    const el = $(`stats${k}`)
    if (!el) return
    const b = el.querySelectorAll('b')
    b[0].textContent = nf.format(s.vehicles)
    b[1].textContent = s.meanSpeed.toFixed(0)
    b[2].textContent = nf.format(s.stopped)
  }

  function setDelta(sb, sa) {
    const items = [
      ['Mean speed', sb.meanSpeed, sa.meanSpeed, 'higher', ' km/h'],
      ['Stopped vehicles', sb.stopped, sa.stopped, 'lower', ''],
      ['Vehicles on road', sb.vehicles, sa.vehicles, null, ''],
    ]
    $('delta').innerHTML = items
      .map(([label, b, a, better, unit]) => {
        const d = Math.round(a) - Math.round(b)
        const good = better === null || d === 0 ? null : (better === 'higher') === d > 0
        const cls = good === null ? '' : good ? 'good' : 'bad'
        const sign = d > 0 ? '+' : d < 0 ? '−' : '±'
        return `<div><span>${label}</span><span class="num"><b class="b">${b.toFixed(0)}</b> → <b class="a">${a.toFixed(0)}</b>
          <b class="d ${cls}">${sign}${Math.abs(d)}${unit}</b></span></div>`
      })
      .join('')
  }

  // ------------------------------------------------------------------ main
  async function main() {
    if (typeof maplibregl === 'undefined' || typeof deck === 'undefined') {
      fail('The map libraries could not be loaded from /vendor/ (open the dashboard through the website).')
      return
    }
    let sides
    try {
      sides = await Promise.all(
        CFG.sides.map(async (s) => {
          const base = `${CFG.base}/${encodeURIComponent(s.id)}`
          const [meta, net] = await Promise.all([fetchJson(`${base}/meta.json`), fetchJson(`${base}/network.json`)])
          return { ...s, base, meta, net, project: makeProject(net.origin), limit: net.speedLimit, store: new ChunkStore(base, meta) }
        }),
      )
    } catch (e) {
      fail(
        `The animation files could not be loaded (${e.message}). Open the dashboard through the website ` +
          `(/simulation/), which serves /animations/, and build the run with tools/build_animation.py.`,
      )
      return
    }
    buildUi(sides)

    const tStart = Math.min(...sides.map((s) => s.meta.t0))
    const tEnd = Math.max(...sides.map((s) => s.meta.t0 + (s.meta.frames - 1) * s.meta.dt))
    const step = Math.min(...sides.map((s) => s.meta.dt))
    let time = Math.min(tEnd, Math.max(tStart, CFG.startT))
    let playing = CFG.autoplay
    let speed = CFG.speed
    const slider = $('time')
    slider.min = tStart
    slider.max = tEnd
    slider.step = step

    // camera: road view = ROAD_SPAN_M across the map, centred on the road nearest the network centre
    const all = sides[0]
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity
    for (const l of all.net.lanes) {
      for (let i = 0; i < l.pts.length; i += 2) {
        const [lon, lat] = all.project(l.pts[i], l.pts[i + 1])
        minX = Math.min(minX, lon); maxX = Math.max(maxX, lon); minY = Math.min(minY, lat); maxY = Math.max(maxY, lat)
      }
    }
    const [w, h] = all.net.size
    let best = null
    let bestD = Infinity
    for (const l of all.net.lanes) {
      if (l.internal) continue
      for (let i = 0; i < l.pts.length; i += 2) {
        const d = (l.pts[i] - w / 2) ** 2 + (l.pts[i + 1] - h / 2) ** 2
        if (d < bestD) { bestD = d; best = [l.pts[i], l.pts[i + 1]] }
      }
    }
    const roadCenter = all.project(best[0], best[1])
    const roadZoom = (width) => Math.log2((40075016.686 * Math.cos((CFG.lat0 * Math.PI) / 180) * width) / (512 * ROAD_SPAN_M))

    const maps = sides.map((s, k) => {
      const el = $(`map${k}`)
      const map = new maplibregl.Map({
        container: el,
        style: STYLE,
        center: roadCenter,
        zoom: roadZoom(el.clientWidth || 900),
        maxZoom: 21.5,
        dragRotate: false,
        pitchWithRotate: false,
        // The © OpenStreetMap credit is printed under the player instead of the (i) button.
        attributionControl: false,
        // The map sits inside a scrolling page: plain wheel scrolls the page, Ctrl + wheel (or two fingers) zooms.
        cooperativeGestures: true,
      })
      map.touchZoomRotate.disableRotation()
      if (k === sides.length - 1) map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right')
      const overlay = new deck.MapboxOverlay({
        interleaved: false,
        layers: [],
        getTooltip: ({ object }) => {
          if (!object || object.v === undefined) return null
          const ti = s.meta.vehicleType[object.v]
          return { text: `${s.meta.vehicleIds[object.v]}\n${(s.meta.types[ti] || {}).id || ''}\n${object.s.toFixed(1)} km/h`, className: 'tip' }
        },
      })
      map.addControl(overlay)
      return { map, overlay, statics: staticLayers(s, `s${k}`), labels: labelLayers(`s${k}`) }
    })
    // one camera for both maps
    let syncing = false
    maps.forEach((m, k) =>
      m.map.on('move', () => {
        if (syncing) return
        syncing = true
        maps.forEach((o, i) => i !== k && o.map.jumpTo({ center: m.map.getCenter(), zoom: m.map.getZoom() }))
        syncing = false
      }),
    )

    const roadView = () => maps[0].map.easeTo({ center: roadCenter, zoom: roadZoom(maps[0].map.getContainer().clientWidth), duration: 600 })
    const wholeView = () => maps[0].map.fitBounds([[minX, minY], [maxX, maxY]], { padding: 30, duration: 600 })
    $('road-view').onclick = roadView
    const namesBtn = $('names')
    const syncNames = () => {
      namesBtn.setAttribute('aria-pressed', String(showNames))
      namesBtn.textContent = showNames ? 'Hide names' : 'Show names'
    }
    namesBtn.style.display = CFG.basemap ? '' : 'none'
    namesBtn.onclick = () => {
      showNames = !showNames
      syncNames()
    }
    syncNames()
    $('whole-view').onclick = wholeView

    const setPlaying = (p) => {
      playing = p
      $('play').classList.toggle('playing', p)
      $('play').setAttribute('aria-label', p ? 'Pause' : 'Play')
    }
    const seek = (t) => { time = Math.min(tEnd, Math.max(tStart, t)) }
    const setSpeed = (v) => {
      speed = v
      document.querySelectorAll('#speeds button').forEach((b) => b.classList.toggle('on', Number(b.dataset.speed) === v))
    }
    setPlaying(playing)
    setSpeed(speed)
    $('play').onclick = () => {
      if (!playing && time >= tEnd) seek(tStart)
      setPlaying(!playing)
    }
    $('restart').onclick = () => seek(tStart)
    slider.oninput = () => seek(Number(slider.value))
    $('speeds').onclick = (e) => {
      const v = Number(e.target.dataset && e.target.dataset.speed)
      if (v) setSpeed(v)
    }
    document.addEventListener('keydown', (e) => {
      if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return
      if (e.key === ' ') { e.preventDefault(); $('play').click() }
      else if (e.key === 'ArrowRight') seek(time + 10)
      else if (e.key === 'ArrowLeft') seek(time - 10)
    })

    let last = performance.now()
    let lastUi = 0
    const tick = (now) => {
      const elapsed = Math.min(0.1, (now - last) / 1000)
      last = now
      const zoom = maps[0].map.getZoom()
      const bb = maps[0].map.getBounds()
      const pad = 0.002
      const bounds = [bb.getWest() - pad, bb.getSouth() - pad, bb.getEast() + pad, bb.getNorth() + pad]
      let buffering = false
      const stats = []
      sides.forEach((s, k) => {
        const r = vehicleLayers(s, `s${k}`, time, zoom, bounds, !playing)
        if (r.stats.buffering) buffering = true
        stats.push(r.stats)
        // names above the road surface, below the vehicles
        maps[k].overlay.setProps({ layers: [...maps[k].statics(zoom), ...(showNames ? maps[k].labels : []), ...r.layers] })
      })
      const err = sides.map((s) => s.store.error).find(Boolean)
      if (err) fail(`Vehicle data could not be loaded: ${err}`)
      else $('loading').style.display = buffering ? 'flex' : 'none'

      if (playing && !buffering) {
        time += elapsed * speed
        if (time >= tEnd) { time = tEnd; setPlaying(false) }
      }
      if (now - lastUi > 120) {
        lastUi = now
        stats.forEach((s, k) => setStats(k, s))
        if (sides.length > 1) setDelta(stats[0], stats[1])
        if (document.activeElement !== slider) slider.value = time
        $('clock').innerHTML = `${fmtClock(time)}<span> / ${fmtClock(tEnd)}</span>`
      }
      requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
  }

  main()
})()
