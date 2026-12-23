(() => {
    "use strict";
    const $ = id => document.getElementById(id);
    const canvas = $("canvas"), splash = $("splash"), start = $("start");
    const progress = $("progress"), status = $("status"), guide = $("guide");
    const details = [...document.querySelectorAll("#detail input")];
    const about = {
        2: "Every model and texture in full. For computers and recent phones with memory to spare.",
        1: "The same people and rooms, with the smaller street textures of the iPhone game.",
        0: "Plainer strangers and a softer picture. For older phones."
    };
    const keep = {
        get: key => { try { return localStorage.getItem(key); } catch { return null; } },
        set: (key, value) => { try { value === null ? localStorage.removeItem(key) : localStorage.setItem(key, value); } catch {} }
    };
    const coarse = matchMedia("(pointer: coarse)").matches;
    let game, finger = coarse, reads = {}, turn = 0;
    addEventListener("pointerdown", event => { finger = event.pointerType !== "mouse"; }, true);

    // The page picks what suits the device. A choice is remembered.
    function chosen() {
        const wanted = new URLSearchParams(location.search).get("detail") ?? keep.get("marlow.detail");
        let detail = /^[012]$/.test(wanted ?? "") ? +wanted : coarse ? 1 : navigator.deviceMemory < 4 ? 0 : 2;
        // A phone out of memory closes a page without a word. Do not walk into it again.
        const opening = keep.get("marlow.opening");
        keep.set("marlow.opening", null);
        if (opening !== null && detail > 0 && detail >= +opening) {
            detail = Math.max(0, +opening - 1);
            keep.set("marlow.detail", detail);
            return [detail, "The game did not open at the higher detail last time, so it is one step lower now."];
        }
        return [detail, about[detail]];
    }
    function state(value) {
        splash.dataset.state = value;
        const actionable = value === "ready" || value === "error";
        start.hidden = !actionable;
        progress.parentElement.hidden = actionable;
        $("failure").hidden = value !== "error";
        $("help").hidden = value === "starting";
    }

    // On our own network the server's log says how far a device came. A phone
    // that runs out of memory says nothing itself.
    const trace = text => {
        if (/\.ts\.net$|^localhost$|^127\./.test(location.hostname))
            fetch("trace/" + encodeURIComponent(text), {method: "HEAD", keepalive: true}).catch(() => {});
    };
    // These two callbacks also handle failures after the module has loaded.
    window.marlowError = error => {
        if (splash.dataset.state === "error") return;
        trace("error " + (error?.message || error));
        if (document.pointerLockElement === canvas) document.exitPointerLock();
        if (document.fullscreenElement === canvas) document.exitFullscreen().catch(() => {});
        guide.close();
        splash.hidden = false;
        state("error");
        $("failure").textContent = error?.message || String(error || "The game stopped unexpectedly.");
        start.querySelector("span").textContent = "Retry";
        start.focus();
    };
    window.marlowPart = (step, steps) => {
        if (splash.dataset.state !== "starting") return;
        trace("step " + step);
        progress.value = step / (steps + 1);
        $("percent").textContent = Math.floor(progress.value * 100) + "%";
    };
    window.marlowReady = () => {
        if (splash.dataset.state !== "starting") return;
        // The first rendered frame is already under the title. Let it present
        // before fading out the artwork and releasing the loading screen.
        state("playing");
        trace("open");
        for (const seconds of [5, 20, 60, 180]) setTimeout(() => trace("alive after " + seconds), seconds * 1000);
        canvas.focus({preventScroll:true});
        setTimeout(() => keep.set("marlow.opening", null), 20000);
        const awake = () => document.visibilityState === "visible" && navigator.wakeLock?.request("screen").catch(() => {});
        awake();
        document.addEventListener("visibilitychange", awake);
        setTimeout(() => {
            if (splash.dataset.state === "playing") splash.hidden = true;
        }, 550);
    };

    $("help").onclick = () => guide.showModal();
    guide.onclick = event => {
        if (event.target !== guide) return;
        const bounds = guide.getBoundingClientRect();
        if (event.clientX < bounds.left || event.clientX > bounds.right ||
            event.clientY < bounds.top || event.clientY > bounds.bottom) guide.close();
    };
    start.onclick = () => {
        if (splash.dataset.state === "error") return location.reload();
        if (splash.dataset.state !== "ready") return;
        state("starting");
        status.textContent = "Opening the city";
        $("bytes").textContent = "Preparing lighting and reflections";
        $("percent").textContent = "";
        progress.removeAttribute("value");
        window.MarlowTouch = finger;
        window.MarlowDetail = +details.find(input => input.checked).value;
        keep.set("marlow.opening", window.MarlowDetail);
        trace(`play detail ${window.MarlowDetail} touch ${finger} astc ${reads.astc} hdr ${reads.hdr} ${innerWidth}x${innerHeight}@${devicePixelRatio}`);
        // Android hides its bars. An iPhone does so from the Home Screen.
        if (finger && /Android/.test(navigator.userAgent))
            document.documentElement.requestFullscreen?.({navigationUI:"hide"}).catch(() => {});
        try {
            game.callMain([]);
        } catch (error) {
            window.marlowError(error);
        }
    };
    addEventListener("pagehide", () => keep.set("marlow.opening", null));
    // Safari zooms by pinch and double tap whatever the page asks.
    for (const kind of ["gesturestart", "dblclick"]) document.addEventListener(kind, event => event.preventDefault());
    canvas.addEventListener("contextmenu", event => event.preventDefault());
    canvas.addEventListener("webglcontextlost", () => {
        window.marlowError("The graphics connection was lost. Retry to reload the city.");
    });

    // Cached packs can deliver hundreds of chunks between paints.
    let pending = false, received = 0;
    function showProgress(loaded, total) {
        received = loaded;
        if (pending) return;
        pending = true;
        requestAnimationFrame(() => {
            pending = false;
            paintProgress(received, total);
        });
    }
    function paintProgress(loaded, total) {
        if (splash.dataset.state !== "loading" || !(total > 0)) return;
        const complete = loaded >= total;
        const description = complete ? "Preparing the city" : "Loading the city";
        if (status.textContent !== description) status.textContent = description;
        progress.value = loaded / total;
        $("percent").textContent = Math.floor(progress.value * 100) + "%";
        $("bytes").textContent = Math.round(loaded / 1e6) + " / " + Math.round(total / 1e6) + " MB";
    }

    async function prepare() {
        if (location.protocol === "file:") throw Error("Serve this folder over HTTP to load the game.");
        if (!window.MarlowAssets || !window.createMarlow) throw Error("The player files could not load. Check your connection and retry.");
        if (!window.WebAssembly || !window.DecompressionStream) throw Error("Use a browser that supports WebAssembly and gzip streaming.");

        // Check support before starting the large download. The game creates
        // its own context later with the attributes required by Sokol.
        const gl = document.createElement("canvas").getContext("webgl2", {antialias:false, depth:false});
        const hdr = gl && (gl.getExtension("EXT_color_buffer_float") || gl.getExtension("EXT_color_buffer_half_float"));
        const blocks = gl?.getExtension("WEBGL_compressed_texture_astc");
        const glow = !!blocks?.getSupportedProfiles().includes("hdr");
        reads = {astc: !!blocks, hdr: !coarse && glow, glow, touch: coarse};
        gl?.getExtension("WEBGL_lose_context")?.loseContext();
        if (!hdr) throw Error("Marlow needs WebGL 2 and floating-point color buffers. Enable hardware acceleration or try a different browser.");

        const [detail, why] = chosen();
        for (const input of details) {
            input.checked = +input.value === detail;
            input.onchange = () => {
                keep.set("marlow.detail", input.value);
                $("about").textContent = about[input.value];
                fetchAll(+input.value).catch(window.marlowError);
            };
        }
        $("about").textContent = why;
        await fetchAll(detail);
    }
    async function fetchAll(detail) {
        const mine = ++turn;
        state("loading");
        progress.removeAttribute("value");
        try {
            const [module] = await Promise.all([
                game || window.createMarlow({canvas, noInitialRun:true, onAbort:window.marlowError}),
                window.MarlowAssets.load((loaded, total) => { if (mine === turn) showProgress(loaded, total); }, detail, reads)
            ]);
            game = module;
        } catch (error) {
            if (mine !== turn) return;  // another detail was chosen
            throw error;
        }
        if (mine !== turn || splash.dataset.state !== "loading") return;
        state("ready");
        if (!guide.open && document.activeElement === document.body) start.focus({preventScroll:true});
    }
    prepare().catch(window.marlowError);
})();
