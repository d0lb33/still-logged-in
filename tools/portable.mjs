// Build a single self-contained file from Expo's static web export.
// Blob URLs keep large image sources out of the React tree and inline CSS.
import { readFileSync, writeFileSync } from 'node:fs'
import { extname } from 'node:path'
const mime = { '.png': 'image/png', '.jpg': 'image/jpeg', '.ttf': 'font/ttf', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.world': 'application/octet-stream' }
// Set the theater's dark canvas before the web bundle or inline assets parse.
const icon =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="#18121c" rx="8"/><path d="M7 6h15v4H12v4h10v12H7v-4h10v-4H7z" fill="#fff4de"/><circle fill="#e0f35a" cx="25" cy="9" r="4"/></svg>'
const head =
  '<meta name="theme-color" content="#0D0A10"><link rel="icon" href="data:image/svg+xml;base64,' +
  Buffer.from(icon).toString('base64') +
  '"><style>body{background:#0D0A10}</style>'
const source = readFileSync('dist/index.html', 'utf8')
const html = source.includes('name="theme-color"') ? source : source.replace('</head>', head + '</head>')
writeFileSync('dist/index.html', html)
const external = /<script src="(\/_expo\/static\/js\/web\/[^"]+\.js)" defer><\/script>/
const main = html.match(external)
if (!main) throw Error('Expected a single Expo script')
const script = readFileSync('dist' + main[1], 'utf8').replace(/"(\/assets\/[^"]+)"/g, (_, path) => {
  const type = mime[extname(path)]
  if (!type) throw Error('Unknown asset type ' + path)
  return 'globalThis.marlowAsset("' + type + '","' + readFileSync('dist' + path, 'base64') + '")'
})
const loader = `<script>
globalThis.marlowAsset=function(type,data){
 const binary=atob(data), bytes=new Uint8Array(binary.length)
 for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i)
 return URL.createObjectURL(new Blob([bytes],{type}))
}
</script>`
writeFileSync(
  'The Last Showing.html',
  html.replace(
    external,
    () => loader + '<script>' + script.replace(/<\/script/gi, '<\\/script') + '</script>',
  ),
)
