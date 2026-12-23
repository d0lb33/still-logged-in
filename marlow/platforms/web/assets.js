// The page owns the cold city data. Packs wait compressed in the browser's own
// storage; what one step of opening needs is unpacked for it, and only the file
// the renderer is reading crosses into WebAssembly. No virtual filesystem or
// worker needed.
globalThis.MarlowAssets = (() => {
    "use strict";
    const root = new URL("assets/", document.currentScript.src);
    const least = 0, everything = 2;
    const store = "marlow-packs-3";
    const files = new Map();        // unpacked, until it is read
    const held = new Map();         // packs, where the browser has no store for them
    const pending = new Set();
    const retryAt = new Map();
    const waiting = new Set();
    const opened = [];
    let bundles, parts, cache, running;
    let kinds = [];
    let level = everything;
    let groundReads = 0;

    const url = chunk => new URL(chunk.path, root).href;
    const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

    // Into the browser's store, counting bytes. Nothing half fetched stays there.
    async function fetchPack(chunk, signal, progress) {
        if (cache ? await cache.match(url(chunk)) : held.has(chunk.path)) return progress(chunk.bytes);
        let reported = 0;
        for (let attempt = 0; ; ++attempt) {
            try {
                const response = await fetch(url(chunk), {signal, cache: attempt ? "reload" : "default"});
                if (!response.ok) throw new Error("HTTP " + response.status);
                let received = 0;
                const meter = new TransformStream({
                    transform(bytes, out) {
                        received += bytes.byteLength;
                        if (received > chunk.bytes) throw new Error("Wrong download size");
                        if (received > reported) { progress(received - reported); reported = received; }
                        out.enqueue(bytes);
                    },
                    flush() { if (received !== chunk.bytes) throw new Error("Incomplete download"); }
                });
                const whole = await new Response(response.body.pipeThrough(meter)).blob();
                if (cache) {
                    try { await cache.put(url(chunk), new Response(whole)); return; }
                    catch { cache = null; }     // private window, or a full disk
                }
                held.set(chunk.path, whole);
                return;
            } catch (error) {
                if (signal.aborted || attempt) throw new Error(chunk.parts[0][0] + ": " + error.message);
                await pause(500);
            }
        }
    }
    async function pack(chunk, signal) {
        const kept = await cache?.match(url(chunk));
        if (kept) return kept.body;
        if (!held.has(chunk.path)) await fetchPack(chunk, signal, () => {});
        const again = await cache?.match(url(chunk));
        return again ? again.body : held.get(chunk.path).stream();
    }

    async function inflate(chunk, targets, signal) {
        for (let attempt = 0; ; ++attempt) {
            try {
                const reader = (await pack(chunk, signal)).pipeThrough(new DecompressionStream("gzip")).getReader();
                let part = 0, written = 0;
                for (;;) {
                    const {value, done} = await reader.read();
                    if (done) break;
                    for (let pos = 0; pos < value.length;) {
                        if (part === chunk.parts.length) { await reader.cancel(); throw new Error("Unexpected extra data"); }
                        const [name, offset, size] = chunk.parts[part];
                        const n = Math.min(value.length - pos, size - written);
                        targets.get(name).set(value.subarray(pos, pos + n), offset + written);
                        pos += n;
                        written += n;
                        if (written === size) { ++part; written = 0; }
                    }
                }
                if (part !== chunk.parts.length) throw new Error("Incomplete pack");
                return;
            } catch (error) {
                // A damaged pack is thrown away and fetched once more.
                await cache?.delete(url(chunk));
                held.delete(chunk.path);
                if (signal.aborted || attempt) throw new Error(chunk.parts[0][0] + ": " + error.message);
            }
        }
    }

    async function inTurn(chunks, workers, work) {
        let next = 0;
        const one = async () => { while (next < chunks.length) await work(chunks[next++]); };
        await Promise.all(Array.from({length: workers}, one));
    }
    function lengths(chunks) {
        const sizes = new Map();
        for (const {path, parts} of chunks) {
            if (!/^[0-9a-f]{64}\.pak$/.test(path)) throw new Error("Bad package name");
            for (const [name, offset, size] of parts) {
                if (offset !== (sizes.get(name) || 0) || !Number.isSafeInteger(size) ||
                    size <= 0 || offset + size > 128 * 1024 * 1024)
                    throw new Error("Bad file range for " + name);
                sizes.set(name, offset + size);
            }
        }
        return sizes;
    }
    // What goes by this name: for everybody, and in the kind this browser reads.
    function every(name) {
        return [name, ...kinds.map(kind => name + kind)].filter(key => bundles[key]);
    }
    // Publish only complete bundles. Render frames can ask during the work.
    async function unpack(keys, signal, workers = 3) {
        const chunks = keys.flatMap(key => bundles[key]);
        const targets = new Map();
        for (const [name, size] of lengths(chunks)) targets.set(name, new Uint8Array(size));
        await inTurn(chunks, workers, chunk => inflate(chunk, targets, signal));
        for (const [name, bytes] of targets) files.set(name, bytes);
    }

    async function start(onProgress, detail, astc, hdr, glow, touch, controller) {
        if (typeof DecompressionStream !== "function")
            throw new Error("This browser needs support for gzip DecompressionStream.");
        const {signal} = controller;
        try { cache = await globalThis.caches?.open(store); } catch { cache = null; }
        // The smaller packs omit only texture levels the renderer would discard
        // below the highest detail (main.cpp asks for the same MarlowDetail).
        // A phone keeps its pictures in blocks, a quarter of the memory.
        const manifestName = (touch && astc ? detail < everything ? "phone" : "phone-full"
                                            : detail < everything ? "mobile" : "manifest") + ".json";
        const response = await fetch(new URL(manifestName, root), {cache: "no-cache", signal});
        if (!response.ok) throw new Error("City manifest: HTTP " + response.status);
        const manifest = await response.json();
        if (manifest.version !== 3) throw new Error("Unsupported city pack");
        bundles = manifest.bundles;
        kinds = ["-" + (astc ? "astc" : "plain"), "~" + (hdr ? "hdr" : "ldr"), "+" + (glow ? "glow" : "dim")];
        parts = manifest.parts.map(keys => keys.flatMap(key => every(key.replace(/[-~+]$/, ""))).filter((key, i, all) => all.indexOf(key) === i));
        level = detail;
        const later = manifest.later.filter(key => !/[-~+](astc|plain|hdr|ldr|glow|dim)$/.test(key) || kinds.some(kind => key.endsWith(kind)));
        const chunks = [...parts.flat(), ...later].flatMap(key => bundles[key]);
        lengths(chunks);
        const total = chunks.reduce((sum, chunk) => sum + chunk.bytes, 0);
        let loaded = 0, last = 0;
        onProgress(0, total);
        try {
            await inTurn(chunks, 4, chunk => fetchPack(chunk, signal, n => {
                loaded += n;
                if (loaded < total && loaded - last >= 256 * 1024) onProgress(last = loaded, total);
            }));
        } catch (error) {
            controller.abort();
            throw error;
        }
        if (signal.aborted) throw new DOMException("Replaced", "AbortError");
        onProgress(total, total);
        tidy().catch(() => {});
    }
    // Packs of an earlier version of the game.
    async function tidy() {
        for (const name of await caches.keys())
            if (name.startsWith("marlow-packs") && name !== store) await caches.delete(name);
        if (!cache) return;
        const wanted = new Set();
        for (const name of ["manifest.json", "mobile.json", "phone.json", "phone-full.json"])
            for (const chunks of Object.values((await (await fetch(new URL(name, root), {cache: "no-cache"})).json()).bundles))
                for (const chunk of chunks) wanted.add(url(chunk));
        for (const request of await cache.keys()) if (!wanted.has(request.url)) await cache.delete(request);
    }

    // One step of opening the game. The next is unpacked once this one has been read.
    function part(index) {
        if (!opened[index]) {
            opened[index] = "busy";
            const from = performance.now();
            unpack(parts[index], running.signal, level < everything ? 2 : 4).then(() => {
                opened[index] = "ready";
                globalThis.marlowPart?.(index + 1, parts.length);
                console.info(`Marlow: part ${index + 1} unpacked in ${Math.round(performance.now() - from)} ms`);
            }, error => globalThis.marlowError(error));
        }
        return opened[index] === "ready";
    }

    // Keep distant geometry on screen until every file of a detailed block, or
    // of whatever else the game asks for by name, is ready. Streets, voices and
    // the rest do not wait for each other.
    const lanes = {t: {most: 2, spare: 4}, v: {most: 6, spare: 12}, other: {most: 4, spare: 12}};
    const laneOf = name => name.startsWith("t_") ? "t" : name.startsWith("v_") ? "v" : "other";
    function blockReady(name) {
        if (level === least && /^(p_|wear_)/.test(name)) return false;
        const lane = laneOf(name);
        const keys = every(name);
        if (!keys.length) return false;
        if (keys.every(key => bundles[key].every(chunk => chunk.parts.every(part => files.has(part[0]))))) {
            waiting.delete(name);
            return true;
        }
        if (pending.has(name) || retryAt.get(name) > performance.now() ||
            [...pending].filter(key => laneOf(key) === lane).length >= lanes[lane].most) return false;
        pending.add(name);
        unpack(keys, running.signal, 2).then(() => {
            retryAt.delete(name);
            waiting.add(name);
            // A reset or quick change of direction can strand a completed
            // request nobody reads any more.
            const alike = [...waiting].filter(key => laneOf(key) === lane);
            if (alike.length > lanes[lane].spare) {
                waiting.delete(alike[0]);
                for (const key of every(alike[0])) for (const chunk of bundles[key])
                    for (const part of chunk.parts) files.delete(part[0]);
            }
        }).catch(error => {
            retryAt.set(name, performance.now() + 15000);
            console.warn("Marlow: going on without " + name, error);
        }).finally(() => pending.delete(name));
        return false;
    }

    return {
        // Another detail stops the download of the one before. What both share is kept.
        load(onProgress = () => {}, detail = everything, {astc = false, hdr = false, glow = false, touch = false} = {}) {
            running?.abort();
            files.clear();
            groundReads = 0;
            running = new AbortController();
            return start(onProgress, detail, astc, hdr, glow, touch, running);
        },
        part,
        blockReady,
        held: () => [...files].map(([name, bytes]) => [name, bytes.byteLength]),
        read(name, heap, ptr, size) {
            const bytes = files.get(name);
            if (!bytes) {
                if (!/^(actor_.*\.astc|spill\.astc|h_.*)$/.test(name)) console.warn("Marlow: no " + name);
                return 0;
            }
            if (!size) return bytes.byteLength;
            if (size !== bytes.byteLength) return 0;
            heap.set(bytes, ptr);
            // Small tables have several readers. Ground collision and puddles
            // each use their map once. Everything else is read once and then
            // lives in the game or on the graphics chip.
            const once = bytes.byteLength > 4 << 20 || /^([a-z]_|metal|room_|actor_|bent|long|wreck|spill|city|episode)/.test(name);
            if (once && (name !== "ground.bin" || ++groundReads === 2)) files.delete(name);
            return size;
        }
    };
})();
