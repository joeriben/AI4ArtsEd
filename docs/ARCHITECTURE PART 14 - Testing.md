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
strict xfails; the stage that fixes a finding removes its marker (Stages 1
to 3 have removed theirs; none remains). Neither reaches a model, the
machine's ComfyUI, the GPU service or a provider.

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

### Layout invariants

`test_browser_ui_layout_invariants.py` drives the same Chromium and Playwright
(helper `browser_ui_layout_invariants.mjs`) against `dist/` and a mock API and
measures two invariants:

- the header: the policy panel (`components/PolicyChips.vue`) stands at least
  12 px inside the window, the mode selector keeps at least 8 px to the groups
  on either side, the page is no wider than the window, and the panel's filter
  cell reads "ADULTS", "KIDS" or "RESEARCH" as the level is set, in all
  eleven locales (`ar` and `he` right to left), at the filter levels "adult",
  "kids" and "research" and at window widths of 1440, 1600, 1920 and 2056 px; at 1280 px
  the panel is not shown;
- the preparing column of 28 instruments (the first `section.cmp-column` of
  the page) ends 12 px (±2) above the strip below its work area, the drawer
  of runs where the page has one, else the favourites strip, at 2056 × 1200
  and 1440 × 900.

An AssertionError is a finding about the page; a RuntimeError is a
measurement that did not take place (the helper failed, a locale or an
instrument went unmeasured, the panel did not show its six cells). Three rules
of `test_element_structure_policy.py` keep the causes out of the source: R4,
no bottom margin of its own on a `section.cmp-column`; R5, the panel's
columns are `max-content`, never `fr`; R6, the filter cell's four labels
(`KIDS`, `YOUTH`, `ADULTS`, `RESEARCH`, with no `SAFETY=` prefix; the hover
tooltip names the category) and their colours (green, green, amber, red) stand
untranslated on their levels in the component, which reads no
`policyChips.levels`, and `src/i18n/en.ts` and `src/i18n/de.ts` hold no
`levels` object in `policyChips`, no `policyChips.levels` and neither "legal
check only" nor "Rechtsprüfung". The pre-commit hook applies R6 to these two
locale files when they are staged. The test skips where Chromium or
Playwright is missing and measures `dist/` as built.

### Export gate

`scripts/public_export/export.sh` replaces the tracked files of the public
checkout with the public files of a commit and commits them there; it pushes
nothing. Every check runs before the first write to that checkout, and a
failed check stops the export with the checkout as it was:

- on the exported tree: the surface checks `test_public_surface_clean.py`
  and `test_no_secrets_in_code.py`;
- on a copy of that tree, made a repository of its own: the installation
  tests, the SSoT tests and `test_element_structure_policy.py`, then
  `npm run build`, then both browser tests against that build.

The export does not start without `/usr/bin/chromium-browser`, node, npm and
the Playwright package in `public/ai4artsed-frontend/node_modules`: the
browser tests skip without them, and a skipped test reports no failure. The
copy builds in a `node_modules` directory of its own with one link per
package. A link to the whole directory would give copy and checkout the same
build info of the type check (`node_modules/.tmp`), and since `git archive`
dates every file at its commit, each side then reported the other's files as
up to date without checking them. No `node_modules`, `dist` or `__pycache__`
reaches the exported tree. `test_public_export_gates.py` holds this order: it
reads the script statement by statement, and it runs the script without node,
without npm and without Playwright and checks that it stops before it creates
a temporary directory or touches the target.

### Running Tests

```bash
cd devserver && pytest                                   # DevServer
cd gpu_service && pytest tests                           # GPU service
cd public/ai4artsed-frontend && npm run test:unit        # frontend units
cd public/ai4artsed-frontend && npm run type-check       # frontend types
```

---
