// Test the shipping streaming loader without starting a browser or HTTP server.
// Run after tools/web.sh. A fresh realm for each profile models a new tab.
import assert from 'node:assert/strict'
import { access, readFile } from 'node:fs/promises'
import { setTimeout as delay } from 'node:timers/promises'
import { runInNewContext } from 'node:vm'

const build = new URL('../build/', import.meta.url)
const root = new URL('web/', build)
const script = new URL('assets.js', root)
const loader = await readFile(script, 'utf8')
const all = ['web-voices/', 'content/', 'original/']
// A phone that reads no light in blocks gets the plain one, at the size for phones.
const profiles = {
    manifest: { from: all, detail: 2, reads: { astc: true, hdr: true, glow: true } },
    mobile: { from: ['light/web/', 'mobile/content/', ...all], detail: 1, reads: {} },
    'phone-full': { from: ['web-astc/full/', ...all], detail: 2, reads: { astc: true, glow: true, touch: true } },
    'phone-full, dim': { file: 'phone-full', dim: 'mobile/content/', from: ['web-astc/full/', ...all], detail: 2, reads: { astc: true, touch: true } },
    phone: { from: ['web-astc/small/', 'mobile/content/', ...all], detail: 1, reads: { astc: true, glow: true, touch: true } }
}

// The browser's own store, as far as the page uses it.
function storage() {
    const kept = new Map()
    const key = request => request.url ?? request
    return { kept, open: async () => ({
        match: async url => kept.has(key(url)) ? new Response(kept.get(key(url))) : undefined,
        put: async (url, response) => { kept.set(key(url), await response.blob()) },
        delete: async url => kept.delete(key(url)),
        keys: async () => [...kept.keys()].map(url => ({ url }))
    }), keys: async () => [], delete: async () => true }
}

async function test(title, { from, detail, reads, file = title, dim }) {
    const manifest = JSON.parse(await readFile(new URL(`assets/${file}.json`, root)))
    const names = key => new Set(manifest.bundles[key].flatMap(c => c.parts.map(p => p[0])))
    let truncated, recovered = false, requests = 0, failed
    // One profile without a store: a private window.
    const caches = title === 'mobile' ? undefined : storage()
    const tab = {
        URL, Response, console: { ...console, info() {} }, setTimeout, AbortController, DecompressionStream, TransformStream,
        performance, caches, marlowError: error => { failed = error },
        document: { currentScript: { src: script.href } },
        async fetch(url) {
            const data = await readFile(new URL(url))
            if (!String(url).endsWith('.json')) {
                if (++requests === 1) {
                    // Exercise a partial download and retry.
                    truncated = String(url)
                    return new Response(data.subarray(0, data.length - 32))
                } else if (String(url) === truncated) recovered = true
            }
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
    }, detail, reads)
    assert(recovered && received === expected && received > 0)
    // Everything the game asks for before the first street further off has been downloaded.
    const launch = requests

    async function consume(name) {
        let bytes
        for (const folder of dim && /^t_.*\.tex$/.test(name) ? [dim] : from) {
            const path = new URL(folder + name, build)
            if (await access(path).then(() => true, () => false)) { bytes = await readFile(path); break }
        }
        const n = assets.read(name, null, 0, 0)
        assert.equal(n, bytes.length, name)
        const heap = Buffer.alloc(n + 8)
        assert.equal(assets.read(name, heap, 8, n), n)
        assert(bytes.equals(heap.subarray(8)), name)
    }
    async function until(ready, what) {
        const deadline = performance.now() + 15000
        while (!ready()) {
            assert(!failed, failed)
            assert(performance.now() < deadline, 'Timeout: ' + what)
            await delay(5)
        }
    }
    const kinds = ['-' + (reads.astc ? 'astc' : 'plain'), '~' + (reads.hdr ? 'hdr' : 'ldr'), '+' + (reads.glow ? 'glow' : 'dim')]
    const every = name => [name, ...kinds.map(k => name + k)].filter(key => manifest.bundles[key])
    const consumeAll = async name => { for (const key of every(name)) for (const file of names(key)) await consume(file) }
    let largest = 0
    for (const [i, step] of manifest.parts.entries()) {
        await until(() => assets.part(i), 'step ' + i)
        largest = Math.max(largest, assets.held().reduce((sum, f) => sum + f[1], 0))
        for (const name of new Set(step.map(key => key.replace(/[-~+]$/, '')))) await consumeAll(name)
        if (i === 0) await consume('ground.bin') // Collision and water share this resource.
    }
    // All that waits packed, once: people, clothes, crashes, long sounds, every voice and street, and one again.
    const asked = [...new Set(Object.keys(manifest.bundles).map(key => key.replace(/[-~+](astc|plain|hdr|ldr|glow|dim)$/, '')))]
        .filter(name => !manifest.parts.flat().some(key => key.replace(/[-~+]$/, '') === name))
    const before = requests
    for (const name of [...asked, 'jules', 't_marlow', 'v_000']) {
        assert(every(name).length, name)
        await until(() => assets.blockReady(name), name)
        await consumeAll(name)
    }
    if (caches) assert(requests - before <= Object.entries(manifest.bundles).filter(([key]) => /^(t_|p_|wear_)/.test(key))
        .reduce((sum, [, chunks]) => sum + chunks.length, 0), 'Packs of the launch were fetched twice')
    // Small tables stay. Nothing large may.
    const left = assets.held().filter(f => f[1] > 4 << 20)
    assert.equal(left.length, 0, String(left))
    console.log(`${title}: ${launch} packs before Play, at most ${largest >> 20} MB unpacked at once, ${asked.length} more asked for by name. Retry and revisit passed.`)
}

const only = process.argv[2]
for (const [title, profile] of Object.entries(profiles)) if (!only || only === title) await test(title, profile)
