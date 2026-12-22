(() => {
    "use strict";
    const $ = id => document.getElementById(id);
    const canvas = $("canvas"), splash = $("splash"), start = $("start");
    const progress = $("progress"), status = $("status"), guide = $("guide");
    let game;
    function state(value) {
        splash.dataset.state = value;
        const actionable = value === "ready" || value === "error";
        start.hidden = !actionable;
        progress.parentElement.hidden = actionable;
        $("failure").hidden = value !== "error";
        $("help").hidden = value === "starting";
    }

    // These two callbacks also handle failures after the module has loaded.
    window.marlowError = error => {
        if (splash.dataset.state === "error") return;
        if (document.pointerLockElement === canvas) document.exitPointerLock();
        if (document.fullscreenElement === canvas) document.exitFullscreen().catch(() => {});
        guide.close();
        splash.hidden = false;
        state("error");
        $("failure").textContent = error?.message || String(error || "The game stopped unexpectedly.");
        start.querySelector("span").textContent = "Retry";
        start.focus();
    };
    window.marlowReady = () => {
        if (splash.dataset.state !== "starting") return;
        // The first rendered frame is already under the title. Let it present
        // before fading out the artwork and releasing the loading screen.
        state("playing");
        canvas.focus({preventScroll:true});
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
        try {
            game.callMain([]);
        } catch (error) {
            window.marlowError(error);
        }
    };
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
        gl?.getExtension("WEBGL_lose_context")?.loseContext();
        if (!hdr) throw Error("Marlow needs WebGL 2 and floating-point color buffers. Enable hardware acceleration or try a different browser.");

        [game] = await Promise.all([
            window.createMarlow({canvas, noInitialRun:true, onAbort:window.marlowError}),
            window.MarlowAssets.load(showProgress)
        ]);
        if (splash.dataset.state !== "loading") return;
        state("ready");
        if (!guide.open && document.activeElement === document.body) start.focus({preventScroll:true});
    }
    prepare().catch(window.marlowError);
})();
