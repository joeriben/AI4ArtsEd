#!/usr/bin/env python3
"""
The export to the public repository checks before it writes.

`scripts/public_export/export.sh` replaces the tracked files of the public
checkout with the public files of a commit and commits them there. Every check
runs before that write, and a check that cannot run stops the export instead of
passing it:

- the script parses (`bash -n`);
- `/usr/bin/chromium-browser`, node, npm and the Playwright package in
  `public/ai4artsed-frontend/node_modules` are required before anything is
  created: both browser tests skip where Chromium, node or Playwright is
  missing, a skipped test reports no failure, and the build needs npm;
- the copy builds its own frontend (`npm run build` in the copy) in a
  node_modules directory of its own that links each package; a link to the
  whole directory would let checkout and copy share the type check's build
  info in `node_modules/.tmp`, and each would then report the other's files as
  up to date without checking them;
- the installation, SSoT and element-structure tests and both browser tests run
  in the copy, the browser tests after the build, all of them before the first
  write to the target;
- the public tree that is copied into the target gets no node_modules, dist or
  __pycache__.

The static tests read the script as statements: continuation lines joined,
a subshell, group or function that spans lines kept whole, comments dropped.
The behavioural test runs the script with a PATH that lacks a tool, or in a
repository without Playwright, and checks that it stops with the message before
it creates a temporary directory or touches the target.

Run: python3 -m pytest devserver/tests/test_public_export_gates.py -q
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "public_export" / "export.sh"
BASH = shutil.which("bash")
GIT = shutil.which("git")
CHROMIUM = Path("/usr/bin/chromium-browser")

REQUIREMENTS = (
    "/usr/bin/chromium-browser",
    "command -v node",
    "command -v npm",
    '"$MODULES/playwright/package.json"',
)
CHECK_TESTS = (
    "tests/test_install_paths.py",
    "tests/test_install_scripts_are_current.py",
    "tests/test_ssot_consolidation.py",
    "tests/test_element_structure_policy.py",
)
BROWSER_TESTS = (
    "tests/test_browser_ui_layout_invariants.py",
    "tests/test_browser_seminar_resilience.py",
)
FRONTEND_IN_CHECK = '"$CHECK/public/ai4artsed-frontend'
MISSING = "is missing; the browser tests cannot run without it"

_QUOTED = re.compile(r'"(?:\\.|[^"\\])*"|\'[^\']*\'')
_RUNS_NPM = re.compile(r"(?:^|[;&|(])\s*npm\s")


def statements(text: str | None = None) -> list[str]:
    """The script as top-level statements, in order, comments dropped."""
    text = SCRIPT.read_text(encoding="utf-8") if text is None else text
    out, buf, depth = [], [], 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        continued = line.endswith("\\")
        if continued:
            line = line[:-1].rstrip()
        buf.append(line)
        bare = line.replace("\\(", "").replace("\\)", "")
        depth += bare.count("(") - bare.count(")") + bare.count("{") - bare.count("}")
        if not continued and depth <= 0:
            out.append(" ".join(buf))
            buf, depth = [], 0
    assert not buf, "export.sh ends inside a statement: " + " ".join(buf)
    return out


def _first(stmts, pred):
    return next((i for i, s in enumerate(stmts) if pred(s)), None)


def _writes_target(stmt: str) -> bool:
    return 'cd "$TARGET"' in stmt or '"$TARGET"/' in stmt


def _runs_npm(stmt: str) -> bool:
    return bool(_RUNS_NPM.search(_QUOTED.sub('""', stmt)))


def test_the_script_parses():
    assert BASH, "bash is not on PATH"
    done = subprocess.run([BASH, "-n", str(SCRIPT)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_statement_reader_keeps_a_subshell_whole():
    stmts = statements("a \\\n  b\n(unset X\n cd y && z \\\n   w)\n# c\nf() {\n  g\n}\n")
    assert stmts == ["a b", "(unset X cd y && z w)", "f() { g }"]


def test_each_tool_of_the_browser_tests_is_required_before_anything_is_created():
    stmts = statements()
    created = _first(stmts, lambda s: "mktemp" in s)
    written = _first(stmts, _writes_target)
    assert created is not None and written is not None
    refuse = _first(stmts, lambda s: s.startswith("missing()"))
    assert refuse is not None, "export.sh has no missing() that stops it"
    assert ">&2" in stmts[refuse] and "exit 1" in stmts[refuse]
    assert 'MODULES="$REPO/public/ai4artsed-frontend/node_modules"' in stmts
    for need in REQUIREMENTS:
        at = _first(stmts, lambda s, need=need: need in s and "|| missing " in s)
        assert at is not None, f"export.sh does not require {need}"
        assert refuse < at < created, f"{need} is required only after the export has begun"
        assert at < written


def test_the_copy_builds_its_frontend_with_node_modules_of_its_own():
    stmts = statements()
    npm = [i for i, s in enumerate(stmts) if _runs_npm(s)]
    assert npm, "export.sh runs no npm"
    for i in npm:
        assert f"cd {FRONTEND_IN_CHECK}\"" in stmts[i], f"npm runs outside the copy: {stmts[i]}"
    build = _first(stmts, lambda s: _runs_npm(s) and "npm run build" in s)
    assert build is not None, "export.sh does not build the frontend in the copy"

    made = _first(stmts, lambda s: s == f'mkdir {FRONTEND_IN_CHECK}/node_modules"')
    links = [i for i, s in enumerate(stmts) if s.startswith("ln -s")]
    assert made is not None and len(links) == 1
    link = stmts[links[0]]
    assert '"$MODULES"/*' in link and '"$MODULES/.bin"' in link
    assert link.endswith(f'{FRONTEND_IN_CHECK}/node_modules"/')
    assert re.search(r'"\$MODULES"\s', link) is None, "the copy links the checkout's node_modules itself"
    copied = _first(stmts, lambda s: s == 'cp -a "$TMP"/. "$CHECK"/')
    assert copied is not None and copied < made < links[0] < build


@pytest.mark.parametrize("test_file", CHECK_TESTS + BROWSER_TESTS)
def test_each_check_runs_in_the_copy_before_the_target_is_written(test_file):
    stmts = statements()
    written = _first(stmts, _writes_target)
    runs = [i for i, s in enumerate(stmts) if test_file in s]
    assert runs, f"export.sh does not run {test_file}"
    for i in runs:
        assert "-m pytest" in stmts[i] and 'cd "$CHECK' in stmts[i], stmts[i]
        assert i < written, f"{test_file} runs after the target is written"


def test_the_browser_tests_measure_the_build_of_the_copy():
    stmts = statements()
    build = _first(stmts, lambda s: _runs_npm(s) and "npm run build" in s)
    for test_file in BROWSER_TESTS:
        at = _first(stmts, lambda s, f=test_file: f in s)
        assert at is not None and build < at, f"{test_file} runs before the build"
        assert 'cd "$CHECK/devserver"' in stmts[at]


def test_the_public_tree_gets_no_build_products():
    stmts = statements()
    written = _first(stmts, _writes_target)
    for s in stmts:
        if s.startswith(("ln -s", "mkdir")):
            assert '"$CHECK/' in s, f"writes outside the copy: {s}"
        if 'cd "$TMP"' in s:
            assert not _runs_npm(s) and "ln -s" not in s, s
            if '"$PY"' in s:
                assert "PYTHONDONTWRITEBYTECODE=1" in s, f"Python writes bytecode into the public tree: {s}"
    guard = _first(stmts, lambda s: s.startswith('LEAK="$(find "$TMP"'))
    assert guard is not None and guard < written
    for name in ("node_modules", "__pycache__", '"$TMP/public/ai4artsed-frontend/dist"'):
        assert name in stmts[guard]
    assert stmts[guard + 1] == 'if [ -n "$LEAK" ]; then'
    assert "exit 1" in stmts[guard + 1:written]


def _first_missing(bindir: Path, modules: Path) -> str:
    if not os.access(CHROMIUM, os.X_OK):
        return "/usr/bin/chromium-browser " + MISSING
    for tool in ("node", "npm"):
        if not (bindir / tool).exists():
            return f"{tool} (on PATH) " + MISSING
    assert not (modules / "playwright" / "package.json").is_file()
    return "Playwright in public/ai4artsed-frontend/node_modules (npm install there) " + MISSING


def _git(cwd, *args, env):
    return subprocess.run(
        [GIT, "-c", "user.name=export-test", "-c", "user.email=export-test@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
        cwd=cwd, env=env, capture_output=True, text=True, check=True,
    ).stdout


@pytest.mark.skipif(BASH is None or GIT is None, reason="needs bash and git")
@pytest.mark.parametrize("tools", [("git",), ("git", "node"), ("git", "node", "npm")])
def test_a_missing_tool_stops_the_export_before_the_target(tmp_path, tools):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(tmp_path / "home"), GIT_CONFIG_NOSYSTEM="1")
    (tmp_path / "home").mkdir()

    # A repository without node_modules stands in for this checkout, so the run
    # cannot reach anything here; its Python is the one running this test.
    repo = tmp_path / "repo"
    (repo / "venv" / "bin").mkdir(parents=True)
    (repo / "venv" / "bin" / "python").symlink_to(sys.executable)
    _git(repo, "init", "-q", env=env)

    target = tmp_path / "target"
    target.mkdir()
    _git(target, "init", "-q", env=env)
    (target / "README.md").write_text("public\n", encoding="utf-8")
    _git(target, "add", "README.md", env=env)
    _git(target, "commit", "-q", "-m", "init", env=env)
    head = _git(target, "rev-parse", "HEAD", env=env)

    bindir = tmp_path / "bin"
    bindir.mkdir()
    for tool in tools:
        found = shutil.which(tool)
        if found:
            (bindir / tool).symlink_to(found)
    scratch = tmp_path / "scratch"
    scratch.mkdir()

    done = subprocess.run(
        [BASH, str(SCRIPT), str(target)], cwd=repo,
        env={**env, "PATH": str(bindir), "TMPDIR": str(scratch)},
        capture_output=True, text=True, timeout=60,
    )

    assert done.returncode == 1, (done.returncode, done.stderr)
    assert f"export: {_first_missing(bindir, repo / 'public/ai4artsed-frontend/node_modules')}" in done.stderr
    assert not any(scratch.iterdir()), "the export created a temporary directory before refusing"
    assert _git(target, "rev-parse", "HEAD", env=env) == head
    assert _git(target, "status", "--porcelain", env=env) == ""
    assert (target / "README.md").read_text(encoding="utf-8") == "public\n"
