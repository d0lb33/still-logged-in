// JS owns the cold city data. Only the individual file the renderer is
// uploading crosses into WebAssembly. No virtual filesystem or worker needed.
globalThis.MarlowAssets = (() => {
    "use strict";
    const root = new URL("assets/", document.currentScript.src);
    const files = new Map();
    const pending = new Set();
    const retryAt = new Map();
    const waiting = new Set();
    let bundles;
    let boot;
    let groundReads = 0;

    async function unpack(chunk, targets, signal, progress) {
        let reported = 0;
        // A retry overwrites its own file ranges, never another request's.
        for (let attempt = 0; ; ++attempt) {
            try {
                const response = await fetch(new URL(chunk.path, root), {
                    signal, cache: attempt ? "reload" : "force-cache"
                });
                if (!response.ok) throw new Error("HTTP " + response.status);
                let received = 0;
                const meter = new TransformStream({
                    transform(bytes, out) {
                        received += bytes.byteLength;
                        if (received > chunk.bytes) throw new Error("Wrong download size");
                        if (received > reported) {
                            progress(received - reported);
                            reported = received;
                        }
                        out.enqueue(bytes);
                    }
                });
                const reader = response.body.pipeThrough(meter)
                    .pipeThrough(new DecompressionStream("gzip")).getReader();
                let part = 0, written = 0;
                for (;;) {
                    const { value, done } = await reader.read();
                    if (done) break;
                    for (let pos = 0; pos < value.length;) {
                        if (part === chunk.parts.length) {
                            await reader.cancel();
                            throw new Error("Unexpected extra data");
                        }
                        const [name, offset, size] = chunk.parts[part];
                        const n = Math.min(value.length - pos, size - written);
                        targets.get(name).set(value.subarray(pos, pos + n), offset + written);
                        pos += n;
                        written += n;
                        if (written === size) { ++part; written = 0; }
                    }
                }
                if (received !== chunk.bytes || part !== chunk.parts.length)
                    throw new Error("Incomplete download");
                return;
            } catch (error) {
                if (signal.aborted || attempt) throw new Error(chunk.parts[0][0] + ": " + error.message);
                await new Promise(resolve => setTimeout(resolve, 500));
            }
        }
    }

    async function download(keys, onProgress, concurrency) {
        const chunks = keys.flatMap(key => bundles[key]);
        const lengths = new Map();
        for (const {path, parts} of chunks) {
            if (!/^[0-9a-f]{64}\.pak$/.test(path)) throw new Error("Bad package name");
            for (const [name, offset, size] of parts) {
                if (offset !== (lengths.get(name) || 0) || !Number.isSafeInteger(size) ||
                    size <= 0 || offset + size > 128 * 1024 * 1024)
                    throw new Error("Bad file range for " + name);
                lengths.set(name, offset + size);
            }
        }
        const total = chunks.reduce((sum, chunk) => sum + chunk.bytes, 0);
        let next = 0, loaded = 0, last = 0;
        onProgress(0, total);
        function advance(n) {
            loaded += n;
            // Hold the last tick until gzip checksums and sizes have passed.
            if (loaded < total && loaded - last >= 256 * 1024) {
                onProgress(loaded, total);
                last = loaded;
            }
        }
        const targets = new Map();
        const controller = new AbortController();
        async function worker() {
            while (next < chunks.length && !controller.signal.aborted) {
                const chunk = chunks[next++];
                for (const [name] of chunk.parts)
                    if (!targets.has(name)) targets.set(name, new Uint8Array(lengths.get(name)));
                await unpack(chunk, targets, controller.signal, advance);
            }
        }
        try {
            await Promise.all(Array.from({length: concurrency}, worker));
        } catch (error) {
            controller.abort();
            throw error;
        }
        // Publish only complete bundles. Render frames can poll during a fetch.
        for (const [name, bytes] of targets) files.set(name, bytes);
        onProgress(total, total);
    }

    async function start(onProgress) {
        if (typeof DecompressionStream !== "function")
            throw new Error("This browser needs support for gzip DecompressionStream.");
        // Match the renderer's input profile in main.cpp. The mobile pack
        // omits only high-resolution texture levels that it would discard.
        const mobile = globalThis.matchMedia?.("(pointer: coarse)").matches;
        const manifestName = mobile ? "mobile.json" : "manifest.json";
        const response = await fetch(new URL(manifestName, root), {cache: "no-cache"});
        if (!response.ok) throw new Error("City manifest: HTTP " + response.status);
        const manifest = await response.json();
        if (manifest.version !== 1) throw new Error("Unsupported city pack");
        bundles = manifest.bundles;
        await download(manifest.startup, onProgress, mobile ? 3 : 4);
    }

    // Keep distant geometry on screen until both files of a detailed block
    // are ready. Allow browser caching of immutable chunks on return visits.
    function blockReady(name) {
        if (files.has(name + ".bin") && files.has(name + ".tex")) {
            waiting.delete(name);
            return true;
        }
        if (pending.size >= 2 || pending.has(name) || retryAt.get(name) > performance.now())
            return false;
        pending.add(name);
        download([name], () => {}, 2).then(() => {
            retryAt.delete(name);
            waiting.add(name);
            // A reset or quick change of direction can strand a completed
            // request outside the current streaming radius.
            if (waiting.size > 4) {
                const oldest = waiting.values().next().value;
                waiting.delete(oldest);
                files.delete(oldest + ".bin");
                files.delete(oldest + ".tex");
            }
        }).catch(error => {
            retryAt.set(name, performance.now() + 15000);
            console.warn("Marlow: keeping distant geometry for " + name, error);
        }).finally(() => pending.delete(name));
        return false;
    }

    return {
        load(onProgress = () => {}) {
            if (!boot) boot = start(onProgress).catch(error => { boot = null; throw error; });
            return boot;
        },
        blockReady,
        read(name, heap, ptr, size) {
            const bytes = files.get(name);
            if (!bytes) return 0;
            if (!size) return bytes.byteLength;
            if (size !== bytes.byteLength) return 0;
            heap.set(bytes, ptr);
            // Ground collision and puddles each use this map once. Other
            // resources become CPU or GPU resident on their first read.
            if (name !== "ground.bin" || ++groundReads === 2) files.delete(name);
            return size;
        }
    };
})();
