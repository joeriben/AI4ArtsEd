/**
 * The document a generated sketch runs in.
 *
 * One builder, two consumers (Rule #13 — the frame is not written twice): the
 * sandbox the learner reads, edits and runs in, and the hidden frame that takes
 * the one still picture a board card shows. `captureId` is the whole difference
 * between them — given one, the frame hands a single PNG back up to the page
 * that built it and is then thrown away.
 */

/**
 * A payload that contains the characters ending a script element would close it
 * early, and everything after would be parsed as markup instead of run. The
 * builders escape their own terminators; this escapes the machine's.
 */
export function forFrame(code: string): string {
  return code.replace(/<\/(script)/gi, '<\\/$1')
}

/** Text going into the frame's markup, not into its script. */
export function forFrameText(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

/** What a captured frame calls itself when it posts its picture up. */
export const SKETCH_FRAME_MESSAGE = 'sketchFrame'

/**
 * The libraries a generated sketch runs on, served by this server from
 * `public/vendor/` (UCD-591 F1.9). Until 2026-11-30 they came from a public
 * CDN, so every sketch a child ran told a third party that it
 * ran, and the frame trusted whatever that host answered.
 */
export const P5_VENDOR_PATH = '/vendor/p5-1.7.0.min.js'
export const TONE_VENDOR_PATH = '/vendor/Tone-14.8.49.js'

/**
 * A frame is built with `srcdoc` under `sandbox="allow-scripts"`: its origin is
 * opaque, so a relative `src` has nothing to resolve against. The library is
 * named with the origin of the page that builds the frame.
 */
export function vendorScriptUrl(path: string, origin: string = window.location.origin): string {
  return `${origin}${path}`
}

/**
 * The policy of a frame running generated code, first in its `<head>`: scripts
 * only inline, from blob: (Tone's audio worklet) and from this server; no
 * request of its own (`connect-src 'none'`), no picture, sound or font from
 * elsewhere. What a sketch draws or plays it makes itself.
 */
export function frameCspMeta(origin: string = window.location.origin): string {
  return (
    '<meta http-equiv="Content-Security-Policy" content="' +
    `default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob: ${origin}; ` +
    "style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; " +
    "worker-src blob:; connect-src 'none';\">"
  )
}

/**
 * When the picture is offered, in milliseconds. Several moments, not one: p5
 * itself is loaded as a script of its own after the frame is built, so an
 * early canvas is often still empty, and a sketch that builds its scene needs
 * longer again. The page takes the first offer that has something on it and
 * stops listening.
 */
const CAPTURE_AT_MS = [900, 1800, 3000, 4500, 6500]

/**
 * The still picture, handed to the page that built the frame. It runs inside
 * the sandbox, so the only thing it can reach is `parent.postMessage` — and the
 * only thing it sends is a data URL. A canvas that cannot be read (a sketch
 * that loaded a picture from elsewhere taints it) yields nothing, and nothing
 * depends on the picture arriving.
 */
function captureScript(captureId: string): string {
  return `    <script>
        [${CAPTURE_AT_MS.join(', ')}].forEach(function (ms) {
            setTimeout(function () {
                try {
                    var c = document.querySelector('canvas');
                    if (!c) return;
                    // p5 drives draw() from requestAnimationFrame, and a frame
                    // nobody is looking at never gets one: setup() runs, the
                    // canvas exists, and it stays black for as long as it
                    // lives. Ask for the frames outright.
                    if (typeof redraw === 'function' && typeof frameCount !== 'undefined' && frameCount < 24) {
                        redraw(24 - frameCount);
                    }
                    parent.postMessage(
                        { kind: ${JSON.stringify(SKETCH_FRAME_MESSAGE)}, id: ${JSON.stringify(captureId)}, png: c.toDataURL('image/png') },
                        '*'
                    );
                } catch (e) {}
            }, ms);
        });
    <\/script>
`
}

export function p5jsFrame(code: string, captureId = ''): string {
  const codeToRender = forFrame(code)
  if (!codeToRender) return ''

  return `<!DOCTYPE html>
<html>
<head>
    ${frameCspMeta()}
    <style>
        body {
            margin: 0;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            background: #f7fafc;
        }
        canvas {
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .error-display {
            color: #ff6b6b;
            padding: 20px;
            font-family: 'Monaco', 'Menlo', monospace;
            font-size: 13px;
            white-space: pre-wrap;
            max-width: 90%;
            text-align: left;
        }
    </style>
    <script>
        window.onerror = function(msg, url, line, col, error) {
            document.body.innerHTML = '<div class="error-display">Error (line ' + line + '): ' + msg + '<\\/div>';
            return true;
        };
    <\/script>
    <script src="${vendorScriptUrl(P5_VENDOR_PATH)}"><\/script>
</head>
<body>
    <script>
        ${codeToRender}
    <\/script>
${captureId ? captureScript(captureId) : ''}</body>
</html>`
}
