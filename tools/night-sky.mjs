// Original cut-paper street and soft lens flares for NightSky. Rebuild with node tools/night-sky.mjs.
import { PNG } from 'pngjs'
import { writeFileSync } from 'node:fs'

let seed = 113
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * Math.max(0, Math.min(1, t)))
let sheet
function paint(name, width, height, render) {
  sheet = new PNG({ width, height })
  render()
  writeFileSync('assets/reel-' + name + '.png', PNG.sync.write(sheet))
}
function dot(x, y, color, alpha = 1) {
  x = Math.round(x)
  y = Math.round(y)
  if (x < 0 || x >= sheet.width || y < 0 || y >= sheet.height) return
  let i = 4 * (x + sheet.width * y)
  for (let n = 0; n < 3; n++) sheet.data[i + n] = Math.max(0, Math.min(255, color[n]))
  sheet.data[i + 3] = Math.max(0, Math.min(255, Math.round(alpha * 255)))
}
function box(x, y, w, h, color) {
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) dot(x + i, y + j, color)
}
function circle(x, y, r, color) {
  for (let j = -r; j <= r; j++)
    for (let i = -r; i <= r; i++) if (i * i + j * j < r * r) dot(x + i, y + j, color)
}
const centers = [
  [49, 283],
  [137, 260],
  [226, 298],
  [326, 229],
  [434, 280],
  [525, 251],
  [612, 283],
  [704, 260],
  [837, 227],
]
writeFileSync('src/shell/reel-windows.json', JSON.stringify(centers) + '\n')

paint('street', 900, 440, () => {
  const dark = [11, 10, 20],
    rim = [115, 83, 90]
  for (let y = 0; y < 440; y++)
    for (let x = 0; x < 900; x++) {
      const t = y / 320,
        d = Math.hypot(x - 632, y - 91)
      let c = mix([14, 13, 36], [65, 62, 107], t * 1.65)
      c = mix(c, [247, 133, 96], (t - 0.55) * 2.3)
      c = mix(c, [255, 168, 139], Math.exp(-d / 55) * 0.35)
      if (d < 19 && Math.hypot(x - 626, y - 86) > 18) c = [242, 214, 175]
      dot(x, y, c)
    }
  for (let n = 0; n < 2; n++)
    for (let x = -10; x < 900;) {
      const w = 12 + rand() * 45,
        y = 214 + rand() * 62 + n * 20
      const c = mix([106, 77, 101], [40, 35, 65], rand() * 0.4 + n * 0.6)
      box(x, y, w, 150, c)
      box(x + 9, y - 12, 5, 15, c)
      for (let u = 2; u < w - 6; u += 10)
        for (let v = 6; v < 72; v += 15) box(x + u, y + v, 5, 9, mix(c, dark, 0.18))
      x += w
    }
  centers.forEach(([cx, cy], k) => {
    const l = k ? Math.round((cx + centers[k - 1][0]) / 2) : 0
    const r = k < 8 ? Math.round((cx + centers[k + 1][0]) / 2) : 900
    const w = r - l,
      y = cy - 42,
      base = mix([25, 21, 45], [46, 33, 51], rand())
    box(l, y, w, 440 - y, base)
    for (let j = y + 3; j < 440; j += 6)
      for (let i = l + rand() * 9; i < r - 14; i += 15) box(i, j, 14, 5, mix(base, dark, rand() * 0.22))
    box(l, y, 6, 440 - y, dark)
    box(l - 3, y - 24, 8, 26, dark)
    box(l - 5, y - 27, 12, 4, rim)
    box(r - 23, y - 34, 3, 35, dark)
    for (let i = 0; i < 3; i++) box(r - 31, y - 33 + i * 6, 18, 1, dark)
    if (k % 3 !== 2) {
      for (let x = l - 6; x < r + 6; x++) {
        const h = (1 - Math.abs(x - (l + r) / 2) / (w * 0.5 + 6)) * (k === 3 ? 47 : 30)
        box(x, y - h, 1, h + 7, dark)
        box(x, y - h, 1, 2, rim)
      }
    } else {
      box(l - 5, y - 4, w + 9, 14, dark)
      box(l - 4, y - 5, w + 8, 2, rim)
      box(l, y + 4, w, 1, rim)
    }
    box(cx - 18, cy - 26, 36, 54, dark)
    box(cx - 20, cy + 24, 40, 4, [67, 48, 56])
    box(cx - 14, cy - 19, 28, 38, [38, 32, 54])
    box(cx - 1, cy - 19, 3, 38, dark)
    box(cx - 14, cy - 5, 28, 3, dark)
    if (k === 8) {
      box(cx - 55, 267, 110, 105, dark)
      for (let i = -5; i <= 5; i++) {
        const col = i % 2 ? [143, 79, 76] : [201, 156, 125]
        box(cx - 5 + 10 * i, 279, 10, 17, col)
        circle(cx + i * 10, 295, 5, col)
      }
      for (let i = -1; i <= 1; i++) box(cx - 14 + i * 33, 309, 28, 45, [48, 38, 54])
    } else {
      for (let i = -1; i <= 1; i += 2) box(cx - 13 + i * 20, cy + 57, 26, 72, dark)
    }
  })
  for (let x = 0; x < 900; x++) {
    for (let i = 0; i < 2; i++) {
      box(x, 149 + i * 6 + 34 * Math.sin(x / 177), 1, 1, dark)
      box(x, 330 + i * 8 + 37 * Math.sin(x / 160), 1, 2, dark)
    }
    for (let n = 0; n < 4; n++) circle(x, 420 - rand() * 42, 10 + rand() * 16, dark)
  }
  for (let i = 0; i < sheet.data.length; i += 4) {
    const y = i / 3600,
      x = (i / 4) % 900
    const grain = (rand() - 0.5) * 16,
      v = Math.max(0, (y - 337) / 100, 1 - y / 80, 1 - Math.min(x, 900 - x) / 66)
    const tint = mix(sheet.data.slice(i, i + 3), [13, 10, 16], v * 0.9)
    dot(
      x,
      Math.floor(y),
      Array.from(tint, (k) => k + grain),
    )
  }
})
paint('light', 200, 200, () => {
  for (let y = -100; y < 100; y++)
    for (let x = -100; x < 100; x++) {
      const d = Math.hypot(x, y)
      const inside = Math.abs(x) < 15 && Math.abs(y) < 20
      const pane = inside && Math.abs(x) > 1 && Math.abs(y + 4) > 1
      const c = pane ? mix([255, 255, 211], [255, 160, 52], d / 28) : [255, 134, 55]
      const a = pane ? 1 : Math.min(1, Math.exp(-d / 29) * 0.76 + Math.exp(-Math.abs(y) / 3 - d / 53) * 0.33)
      dot(x + 100, y + 100, c, a * Math.min(1, (100 - d) / 15))
    }
})
paint('stars', 900, 440, () => {
  for (let i = 0; i < 170; i++) {
    const x0 = rand() * 900,
      y0 = rand() * 390,
      w = rand() ** 3 * 3 + 0.6
    for (let y = -19; y <= 19; y++)
      for (let x = -19; x <= 19; x++) {
        const d = Math.hypot(x, y)
        if (d > 19) continue
        const a = Math.min(1, Math.exp(-d / w) * 1.7 + Math.exp(-Math.abs(x * y) - d / w))
        const pixel = 4 * (Math.round(x0 + x) + 900 * Math.round(y0 + y))
        if (a * 255 > sheet.data[pixel + 3]) dot(x0 + x, y0 + y, [255, 235, 187], a)
      }
  }
})
