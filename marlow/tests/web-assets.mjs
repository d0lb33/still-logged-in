// Test the shipping streaming loader without starting a browser or HTTP server.
// Run after tools/web.sh. A fresh realm for each profile models a new tab.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { setTimeout as delay } from 'node:timers/promises'
import { runInNewContext } from 'node:vm'

const root = new URL('../build/web/', import.meta.url)
const script = new URL('assets.js', root)
const loader = await readFile(script, 'utf8')
for (const mobile of [false, true]) {
    const source = new URL(mobile ? '../mobile/content/' : '../content/', root)
    const descriptor = new URL(mobile ? 'assets/mobile.json' : 'assets/manifest.json', root)
    const manifest = JSON.parse(await readFile(descriptor))
    const names = key => new Set(manifest.bundles[key].flatMap(c => c.parts.map(p => p[0])))
    let truncated, recovered = false, requests = 0
    const tab = {
        URL, console, setTimeout, AbortController, DecompressionStream, TransformStream, performance,
        document: { currentScript: { src: script.href } },
        matchMedia: query => ({ matches: mobile && query === '(pointer: coarse)' }),
        async fetch(url) {
            const data = await readFile(url)
            if (url.pathname.endsWith('.json')) {
                assert.equal(url.href, descriptor.href)
            } else if (++requests === 1) {
                // Exercise a partial download, the gzip CRC check and retry.
                truncated = url.href
                return new Response(data.subarray(0, data.length - 32))
            } else if (url.href === truncated) recovered = true
            return new Response(data)
        }
    }
    runInNewContext(loader, tab)
    const assets = tab.MarlowAssets
    let received = 0, expected = 0
    await assets.load((n, total) => {
        assert(n >= received && n <= total)
        expected = total
        received = n
    })
    assert(recovered && received === expected && received > 0)
    async function consume(name) {
        const bytes = await readFile(new URL(name, source))
        const n = assets.read(name, null, 0, 0)
        assert.equal(n, bytes.length, name)
        const heap = Buffer.alloc(n + 8)
        assert.equal(assets.read(name, heap, 8, n), n)
        assert(bytes.equals(heap.subarray(8)), name)
    }
    for (const name of names('base')) await consume(name)
    await consume('ground.bin') // Collision and water share this resource.
    const tiles = Object.keys(manifest.bundles).filter(k => k.startsWith('t_'))
    for (const key of [...tiles, 't_marlow']) {
        const deadline = performance.now() + 15000
        while (!assets.blockReady(key)) {
            assert(performance.now() < deadline, 'Timeout fetching ' + key)
            await delay(5)
        }
        for (const name of names(key)) await consume(name)
    }
    console.log(mobile ? 'Mobile' : 'Desktop', tiles.length, 'blocks, retry and revisit passed')
}
