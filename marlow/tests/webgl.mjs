// Run after tools/shaders.sh. Set CHROME to use a specific Chromium binary.
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

const chrome = process.env.CHROME || (process.platform === 'darwin'
    ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'chromium')

// Use the exact shader sources and combined sampler names in the C bindings.
const programs = []
const sources = {}
for (const pass of ['street', 'vehicles', 'hud', 'pond', 'glass', 'story_ui', 'rooms', 'characters']) {
    const before = programs.length
    const header = readFileSync(new URL('../build/generated/' + pass + '.glsl.h', import.meta.url), 'utf8')
    for (const [, name, bytes] of header.matchAll(/static const uint8_t (\w+)_source_glsl300es\[\d+\] = \{([^}]+)\};/g)) {
        sources[name] = Buffer.from(bytes.match(/0x[\da-f]+/gi).map(Number)).toString().replace(/\0+$/, '')
    }
    for (const [, body] of header.matchAll(/if \(backend == SG_BACKEND_GLES3\) \{([\s\S]*?)return &desc;/g)) {
        const [vs, fs] = [...body.matchAll(/_func.source = \(const char\*\)(\w+)_source_glsl300es;/g)].map(m => m[1])
        const samplers = [...body.matchAll(/texture_sampler_pairs\[\d+\].glsl_name = "(\w+)";/g)].map(m => m[1])
        if (!sources[vs] || !sources[fs]) throw Error('Missing ' + pass + ' shader source')
        programs.push({ vs, fs, samplers })
    }
    if (programs.length === before) throw Error('No WebGL programs found, regenerate ' + pass)
}

function check(sources, programs) {
    const gl = document.createElement('canvas').getContext('webgl2')
    if (!gl) throw Error('WebGL 2 unavailable')
    if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float'))
        throw Error('Missing floating point render targets')
    const stages = {}
    for (const [name, source] of Object.entries(sources)) {
        const stage = gl.createShader(programs.some(p => p.vs === name) ? gl.VERTEX_SHADER : gl.FRAGMENT_SHADER)
        gl.shaderSource(stage, source)
        gl.compileShader(stage)
        if (!gl.getShaderParameter(stage, gl.COMPILE_STATUS)) throw Error(name + ' ' + gl.getShaderInfoLog(stage))
        stages[name] = stage
    }

    const size = 96
    const target = gl.createTexture()
    gl.bindTexture(gl.TEXTURE_2D, target)
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, size, size)
    gl.bindTexture(gl.TEXTURE_2D, null)
    gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer())
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, target, 0)
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw Error('RGBA16F framebuffer incomplete')
    gl.viewport(0, 0, size, size)

    let peak = 0, rings = false
    for (const { vs, fs, samplers } of programs) {
        const program = gl.createProgram()
        gl.attachShader(program, stages[vs])
        gl.attachShader(program, stages[fs])
        gl.linkProgram(program)
        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(fs + ' ' + gl.getProgramInfoLog(program))
        gl.useProgram(program)
        let slot = 0
        for (const name of samplers) {
            const location = gl.getUniformLocation(program, name)
            if (location) gl.uniform1i(location, slot++)
        }
        peak = Math.max(peak, slot)
        gl.validateProgram(program)
        if (!gl.getProgramParameter(program, gl.VALIDATE_STATUS)) throw Error(fs + ' ' + gl.getProgramInfoLog(program))
        if (vs === 'ring_vs') {
            // Trigger actual instanced, additive, half-float rendering using
            // the shipping capillary wave pass. Set GL's UV orientation.
            const frame = new Float32Array(24)
            frame[3] = 3
            frame[4] = 1
            frame[23] = -1
            gl.uniform4fv(gl.getUniformLocation(program, 'vertex_frame'), frame)
            // One vec4 per drop, as src/atmosphere.cpp fills it: place, age, and the size from bit 4 on, below zero on water.
            const drops = new Float32Array(4 * 1024).map((_, i) =>
                [(i >> 2) % 32 / 4 - 4, (i >> 7) / 4 - 4, .1 + (i >> 2) % 7 * .08, -(1 + (255 << 4))][i & 3])
            const hit = gl.getAttribLocation(program, 'hit')
            gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
            gl.bufferData(gl.ARRAY_BUFFER, drops, gl.STATIC_DRAW)
            gl.enableVertexAttribArray(hit)
            gl.vertexAttribPointer(hit, 4, gl.FLOAT, false, 0, 0)
            gl.vertexAttribDivisor(hit, 1)
            gl.enable(gl.BLEND)
            gl.blendFunc(gl.ONE, gl.ONE)
            gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, 1024)
            gl.disableVertexAttribArray(hit)
            const data = new Float32Array(size * size * 4)
            gl.readPixels(0, 0, size, size, gl.RGBA, gl.FLOAT, data)
            rings = data.some((v, i) => i % 4 < 2 && Math.abs(v) > .0001)
            if (!data.every(Number.isFinite)) throw Error('Non-finite rain normals')
            gl.disable(gl.BLEND)
        }
        const error = gl.getError()
        if (error) throw Error(fs + ' GL error ' + error)
    }
    if (!rings) throw Error('Empty rain normals')
    if (gl.isContextLost()) throw Error('WebGL context lost')
    const info = gl.getExtension('WEBGL_debug_renderer_info')
    return { renderer: gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER),
        stages: Object.keys(stages).length, programs: programs.length, peakSamplers: peak,
        fragmentUnits: gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS), arrayLayers: gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS) }
}

const dir = mkdtempSync(join(tmpdir(), 'marlow-shader-test-'))
try {
    const path = join(dir, 'test.html')
    writeFileSync(path, '<!doctype html><body><script>try { document.body.textContent = JSON.stringify((' +
        check.toString() + ')(' + JSON.stringify(sources) + ',' + JSON.stringify(programs) +
        ')) } catch (e) { document.body.textContent = JSON.stringify({ error: e.message }) }</script>')
    const dom = execFileSync(chrome, ['--headless', '--enable-gpu', '--no-first-run',
        '--user-data-dir=' + join(dir, 'profile'), '--dump-dom', pathToFileURL(path).href],
        { encoding: 'utf8', timeout: 60000, stdio: ['ignore', 'pipe', 'pipe'] })
    const body = dom.match(/<body>(.*)<\/body>/s)?.[1]
    if (!body) throw Error('Missing WebGL results')
    const result = JSON.parse(body)
    if (result.error) throw Error(result.error)
    console.log(result)
} finally {
    rmSync(dir, { recursive: true, force: true, maxRetries: 3 })
}
