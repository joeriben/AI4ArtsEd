# DevServer Architecture

**Part 14: Testing**

---


### The suites

Four suites, each run from its own directory; none of them needs a model or a
running service.

| Suite | Where | Run |
|-------|-------|-----|
| DevServer | `devserver/tests/` (pytest; `devserver/pytest.ini` keeps `testfiles/` out of the collection) | `cd devserver && pytest` |
| GPU service | `gpu_service/tests/` (pytest) | `cd gpu_service && pytest tests` |
| Frontend units | `public/ai4artsed-frontend/src/**/__tests__/*.spec.ts` (vitest, jsdom) | `cd public/ai4artsed-frontend && npm run test:unit` |
| Frontend types | the whole `src/` under `vue-tsc` | `cd public/ai4artsed-frontend && npm run type-check` |

The pre-commit hook (`scripts/git-hooks/pre-commit`, installed by
`scripts/install-hooks.sh`) runs the policy tests of `devserver/tests/`: with
`--staged` against the index the model literals, the element structures, the
GPU admission coverage, the four i18n gates (label grammar, direct address,
filler phrases, and key parity: every key of `en.ts` in all ten target locales,
`test_i18n_key_parity.py`, gate 7a, whose `INHERITED_MISSING` list only
shrinks) and the public surface; under pytest on a `checkout-index`
copy of the index the config references, the output-config carry list and the
canvas presets. Each of them also runs under pytest with the DevServer suite.

`devserver/testfiles/` holds replay and probe scripts that talk to running
services (ComfyUI, the GPU service, the DevServer) and exit at import time
when their inputs are missing; they are run by hand, never collected.

### Seminar load (UCD-615)

Two DevServer test files reproduce the findings of the seminar of 2026-11 as
strict xfails; the stage that fixes a finding removes its marker (Stage 1 and
Stage 2 have removed theirs; one xfail for Stage 3 remains in the browser
test). Neither reaches a model, the machine's ComfyUI, the GPU service or a
provider.

- `test_seminar_load_harness.py` starts the real app under waitress, the
  public listener and the machine listener (`my_app/utils/machine_listener.py`)
  each on an ephemeral port, with the suite's throwaway lab database, run
  folders in a temporary directory and a threaded mock ComfyUI, and signs in
  25 places: lab-database connections pinned by open streams, a place that
  does not return when its course is reopened, a chat history read
  half-written, a model-availability check that asks a failing ComfyUI once
  per config, and machine calls that answer on the machine listener while
  streams hold every thread of the public one (that test runs the public
  listener with 16 threads, so saturating it takes 16 streams, not
  `config.THREADS`).
  `SEMINAR_HOLD_S` (default 2, clamped to 1.5 to 60 seconds) sets how long
  streams are held: `SEMINAR_HOLD_S=30 pytest tests/test_seminar_load_harness.py`
  is the soak.
- `test_browser_seminar_resilience.py` drives `/usr/bin/chromium-browser`
  through the Playwright already in `public/ai4artsed-frontend/node_modules`
  (helper `browser_seminar_resilience.mjs`, run by `node`; nothing is
  installed) against the built `dist/` and a mock API: a picture that
  answers 503 twice and then 200 (Stage 3), and the generation streams the
  model comparison closes when it unmounts (fixed in Stage 2). It skips where
  Chromium or Playwright is missing, and measures `dist/` as built, so a
  change under `src/` needs `npm run build` first.

### Running Tests

```bash
cd devserver && pytest                                   # DevServer
cd gpu_service && pytest tests                           # GPU service
cd public/ai4artsed-frontend && npm run test:unit        # frontend units
cd public/ai4artsed-frontend && npm run type-check       # frontend types
```

---
