#!/usr/bin/env python3
"""
Policy: every key of en.ts stands in every locale.

en.ts is the reference. A key it carries and a target locale lacks is shown in
English inside that locale's page: vue-i18n falls back to en at runtime, so
nothing errors and nothing is logged, and the gap stays until somebody reads the
page in that language. On 2026-12-01, 11ca14f3 added two keys to en.ts
(`mediaOutput.imageNotArrived`, `mediaOutput.imageUnreadable`) and none to the
ten target locales; twenty older keys stood the same way before it, and no gate
counted any of them. UCD-615 Stage 3 (2026-12-02) replaced the two keys of
11ca14f3 in all eleven locales.

What this file checks, exactly: the dotted keys of every locale module in
`public/ai4artsed-frontend/src/i18n/` (discovered as test_i18n_label_grammar.py
discovers them, parsed with that gate's own scanner), against the keys of
en.ts. A template literal or a block comment the scanner cannot read is a
finding, never a skip. A key a target locale carries beyond en.ts is dead text
the runtime never asks for and is out of scope.

One list holds what is missing today:

  - INHERITED_MISSING: the twenty keys that were missing in all ten target
    locales before 11ca14f3. It only shrinks, against a frozen stock of
    2026-12-01 (`test_the_inherited_missing_list_only_shrinks`), and it shrinks
    WITH the translation: a commit that fills one of them takes its line out in
    the same commit.

A key that en.ts ADDS goes in with its ten translations in the same commit;
the list does not cover a key that was not in en.ts at HEAD.

Sibling of test_i18n_label_grammar.py, whose shape this file follows: lists that
only shrink, a staged-only mode for the hook, a whole-tree mode for pytest.
Enforced as gate 7a in `scripts/git-hooks/pre-commit`.

Run: python3 devserver/tests/test_i18n_key_parity.py
     python3 devserver/tests/test_i18n_key_parity.py --staged
     python3 -m pytest devserver/tests/test_i18n_key_parity.py -q
"""
import hashlib
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import test_i18n_label_grammar as grammar  # noqa: E402

REPO = grammar.REPO
I18N_DIR = grammar.I18N_DIR
I18N_REL = grammar.I18N_REL
TEST_REL = "devserver/tests/test_i18n_key_parity.py"

REFERENCE = "en"
# The ten target locales of 2026-12-01. Discovery finds them; this list makes a
# locale that discovery stops finding (a changed export line, a deleted file) a
# failure instead of one locale fewer to check.
TARGETS = ("ar", "bg", "de", "es", "fr", "he", "ko", "tr", "uk", "zhHant")

# --------------------------------------------------------------------------------
# The debt of 2026-12-01, before 11ca14f3. Each key is missing in all ten
# target locales. Shrinks only; see the frozen stock below.
# --------------------------------------------------------------------------------
INHERITED_MISSING = frozenset({
    "generationError.causeLocalModel",
    "generationError.causeNoKey",
    "generationError.localSilent",
    "generationError.noKey",
    "resonaScene.progressCheck",
    "resonaScene.progressCorrection",
    "resonaScene.progressProfile",
    "resonaScene.progressReview",
    "resonaScene.progressSummary",
    "resonaScene.progressSummaryParts",
    "settings.knowledge.meta.lizenz",
    "settings.knowledge.meta.lizenzGroupCc",
    "settings.knowledge.meta.lizenzGroupOther",
    "settings.knowledge.meta.lizenzNone",
    "settings.knowledge.meta.lizenzOptionsMissing",
    "settings.knowledge.meta.lizenzOtherOption",
    "settings.knowledge.meta.lizenzOtherPlaceholder",
    "settings.knowledge.meta.lizenzPublicDomain",
    "settings.knowledge.meta.lizenzRequired",
    "settings.knowledge.meta.lizenzReserved",
})

# The list as it stood on 2026-12-01. Its sha256 changes only by a decision
# recorded in the commit message: a baseline that can be rewritten silently is
# not a baseline.
INHERITED_MISSING_STOCK = (
    "generationError.causeLocalModel",
    "generationError.causeNoKey",
    "generationError.localSilent",
    "generationError.noKey",
    "resonaScene.progressCheck",
    "resonaScene.progressCorrection",
    "resonaScene.progressProfile",
    "resonaScene.progressReview",
    "resonaScene.progressSummary",
    "resonaScene.progressSummaryParts",
    "settings.knowledge.meta.lizenz",
    "settings.knowledge.meta.lizenzGroupCc",
    "settings.knowledge.meta.lizenzGroupOther",
    "settings.knowledge.meta.lizenzNone",
    "settings.knowledge.meta.lizenzOptionsMissing",
    "settings.knowledge.meta.lizenzOtherOption",
    "settings.knowledge.meta.lizenzOtherPlaceholder",
    "settings.knowledge.meta.lizenzPublicDomain",
    "settings.knowledge.meta.lizenzRequired",
    "settings.knowledge.meta.lizenzReserved",
)
INHERITED_MISSING_STOCK_SHA256 = \
    "a5be8a904376bcdf7c4af488af834ed7f95d80c82c83f8ce0c3e16f17745d1ca"

EXEMPT = INHERITED_MISSING


def _stock_sha256() -> str:
    return hashlib.sha256("\n".join(INHERITED_MISSING_STOCK).encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------------
# The check. Works on sources, so the tree mode and the staged mode share it.
# --------------------------------------------------------------------------------
def keys_of(lang: str, source: str, label: str = None):
    """(set of dotted keys, parser problems) of one locale source."""
    entries, problems = grammar.parse_locale(source, label or f"{lang}.ts")
    return {dotted for dotted, _, _ in entries}, problems


def gaps(sources: dict):
    """(missing, problems) over `sources` ({lang: source}).

    `missing` maps each en.ts key some locale lacks to the sorted locales that
    lack it.
    """
    problems = []
    keys = {}
    for lang in sorted(sources):
        keys[lang], found = keys_of(lang, sources[lang])
        problems.extend(found)
    if REFERENCE not in keys:
        return {}, problems + [f"no {REFERENCE}.ts locale module under {I18N_REL}"]
    reference = keys[REFERENCE]
    missing = {}
    for lang in sorted(keys):
        if lang == REFERENCE:
            continue
        for dotted in reference - keys[lang]:
            missing.setdefault(dotted, []).append(lang)
    return missing, problems


def absent_targets(languages) -> list:
    return [f"target locale {lang} not found under {I18N_REL} -- a locale that is "
            f"no longer discovered is no longer checked"
            for lang in TARGETS if lang not in languages]


def offences(missing: dict, exempt=EXEMPT) -> list:
    return [f"{dotted} missing in {', '.join(langs)}"
            for dotted, langs in sorted(missing.items()) if dotted not in exempt]


def stale(missing: dict) -> list:
    """List entries no locale lacks any more: filled, or gone from en.ts."""
    return [f"INHERITED_MISSING: {key}" for key in sorted(INHERITED_MISSING)
            if key not in missing]


def _tree_sources() -> dict:
    return {lang: grammar._read(lang) for lang in grammar.LANGUAGES}


# --------------------------------------------------------------------------------
# Staged mode.
# --------------------------------------------------------------------------------
def _git(*args):
    return subprocess.run(("git",) + args, cwd=str(REPO),
                          capture_output=True, text=True, check=True).stdout


def _under(names):
    return {name for name in names
            if name.startswith(I18N_REL + "/") and name.endswith(".ts")}


def _staged_report():
    """(lines, blocking) for the commit in front of the gate.

    The check reads every locale out of the INDEX, never the working tree: the
    unstaged edits of other sessions in this shared checkout are theirs. It runs
    only when the commit touches a file of the i18n directory.
    """
    touched = _under(_git("diff", "--cached", "--name-only",
                          "--diff-filter=ACMRD").splitlines())
    if not touched:
        return ([], False)

    sources = {}
    for name in sorted(_under(_git("ls-files", "--", I18N_REL).splitlines())):
        stem = name.rsplit("/", 1)[-1][:-3]
        try:
            source = _git("show", f":{name}")
        except subprocess.CalledProcessError:
            continue
        if grammar._is_locale_source(stem, source):
            sources[stem] = source

    lines = absent_targets(sources)
    missing, problems = gaps(sources)
    lines += problems
    lines += offences(missing)

    # A key en.ts adds stands in all ten locales in the same commit, whatever
    # the lists say: they hold the debt of 2026-12-01, not a key re-added later.
    try:
        head_en, _ = keys_of(REFERENCE, _git("show", f"HEAD:{I18N_REL}/{REFERENCE}.ts"))
    except subprocess.CalledProcessError:
        head_en = set()                                      # no commit yet
    added = sorted(key for key in missing if key in EXEMPT and key not in head_en)
    lines += [f"{key} is new in {REFERENCE}.ts and missing in "
              f"{', '.join(missing[key])}" for key in added]
    if lines:
        return (lines, True)

    # The lists shrink WITH the fix, not after it.
    fixed = stale(missing)
    staged_all = set(_git("diff", "--cached", "--name-only").splitlines())
    if fixed and TEST_REL not in staged_all:
        return ([f"key-parity: this commit fills {len(fixed)} listed key(s): "
                 f"{'; '.join(fixed)}. Remove them from {TEST_REL} and stage that "
                 f"file with this commit -- the list shrinks with the fix, not after "
                 f"it."], True)
    return ([], False)


# --------------------------------------------------------------------------------
# pytest
# --------------------------------------------------------------------------------
def test_every_en_key_stands_in_every_locale():
    sources = _tree_sources()
    missing, problems = gaps(sources)
    bad = absent_targets(sources) + problems + offences(missing) + stale(missing)
    assert not bad, (
        "Every key of en.ts stands in every locale; a key a locale lacks is shown "
        "in English there:\n  " + "\n  ".join(bad)
    )


def test_the_inherited_missing_list_only_shrinks():
    """Membership against a frozen stock, not a count: a count lets one entry be
    swapped for another and stay green."""
    assert _stock_sha256() == INHERITED_MISSING_STOCK_SHA256, (
        "INHERITED_MISSING_STOCK changed. It is the list as it stood on 2026-12-01; "
        "editing it is a decision that belongs in the commit message, not a way "
        "past a red test."
    )
    assert INHERITED_MISSING <= set(INHERITED_MISSING_STOCK), (
        "INHERITED_MISSING grew -- a missing key is a translation, not an entry:\n  "
        + "\n  ".join(sorted(INHERITED_MISSING - set(INHERITED_MISSING_STOCK)))
    )


if __name__ == "__main__":
    if not I18N_DIR.is_dir():
        print(f"key-parity: no {I18N_REL} in this checkout, gate does not apply")
        raise SystemExit(0)

    if "--staged" in sys.argv:
        try:
            lines, blocking = _staged_report()
        except Exception as e:                               # noqa: BLE001
            # A gate that cannot read the commit says so and steps aside.
            print(f"key-parity gate could not read the staged commit ({e}); "
                  f"letting it through", file=sys.stderr)
            raise SystemExit(0)
        if blocking:
            print("\nCOMMIT BLOCKED -- i18n key parity:\n  " + "\n  ".join(lines)
                  + "\n\nEvery key of en.ts stands in all ten target locales in the "
                    "same commit.\nThe lists in " + TEST_REL + " hold the debt of "
                    "2026-12-01 and only shrink.\n", file=sys.stderr)
            raise SystemExit(1)
        raise SystemExit(0)

    sources = _tree_sources()
    missing, problems = gaps(sources)
    bad = absent_targets(sources) + problems + offences(missing) + stale(missing)
    if bad:
        print("\n".join(bad), file=sys.stderr)
        raise SystemExit(1)
    raise SystemExit(0)
