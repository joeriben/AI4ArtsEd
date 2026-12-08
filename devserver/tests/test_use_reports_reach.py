"""Every use report (V 1.3) reaches Help and the lookup tools.

The reports live in docs/use_reports/v1.3/ (V 1.3 since 2026-11-28, UCD-489;
v1.0 to v1.2 stay as records) and are built into
devserver/my_app/knowledge/use_reports.json by
devserver/scripts/build_use_reports.py. They reach Help by two roads: a page
with a catalogue item in platform_items.json is joined by its route, and the
pages without one (Flow, Together, Contesting, Canvas, the Overview of the
Latent Lab) stand in the record's `places` and are joined by the view they
send or, for the overview, by the route; the Model Comparison of the
Transformers Lab and the Tokenizer have had a catalogue item since 3c30e8d1
and go the first road. lookup_place, lookup_scenarios and read_scenario
read the same record.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from file_modules import REPO

USE_REPORTS = REPO / "devserver/my_app/knowledge/use_reports.json"
# The version the record is built from (build_use_reports.VERSION) and the
# header use_report_block writes with it.
VERSION = "1.3"
HEADER = f"Use report V {VERSION} for "

# What the frontend really sends for the pages without a catalogue item
# (usePageContext.formatPageContextForLLM): the view name when the page sets a
# context, the route when it sets none. The modes write their Vue stem; the
# overview writes nothing and keeps the address it was opened under,
# /latent-lab/intro included. The Model Comparison of the Transformers Lab
# (view system_prompt_across_models) and the Tokenizer (latent_text_lab.tokens,
# a tab the lab names) have a catalogue item since 3c30e8d1 and stand in
# ITEM_FOR_VIEW, see test_the_two_pages_with_new_catalogue_text_reach_help.
SENT = {
    "/x2x-flow": "[AKTUELLER KONTEXT]\nAktive Ansicht: x2x_flow",
    "/together": "[AKTUELLER KONTEXT]\nAktive Ansicht: resona",
    "/contesting": "[AKTUELLER KONTEXT]\nAktive Ansicht: ai_persona",
    "/canvas": "[AKTUELLER KONTEXT]\nAktive Ansicht: canvas_workflow",
    "/latent-lab/overview": "[Kontext: Aktive Seite = /latent-lab/overview]",
}
KEPT_ADDRESS = "[Kontext: Aktive Seite = /latent-lab/intro]"
# The line format_mapping_entry() renders once per (a) or (b) entry.
ENTRY = "Learner Expectation (p."


def _record() -> dict:
    return json.loads(USE_REPORTS.read_text(encoding="utf-8"))


def _entries(rec: dict) -> int:
    return len(rec["mapping"]["a"]) + len(rec["mapping"]["b"])


def test_record_loads_with_version_and_33_instruments():
    from my_app.services import platform_items as pi
    data = _record()
    assert data["version"] == VERSION
    assert data["source"]["folder"] == f"docs/use_reports/v{VERSION}"
    assert len(data["instruments"]) == 33
    assert pi.USE_REPORTS["version"] == VERSION
    assert len(pi.USE_REPORTS["by_route"]) == 33


def test_every_instrument_route_reaches_help():
    from my_app.services import platform_items as pi
    from my_app.routes.chat_routes import _use_report_block_for
    data = _record()
    places = {p["route"]: p for p in data["places"]}
    for rec in data["instruments"]:
        route = rec["route"]
        item = pi.item_for_route(route)
        if item:
            block = pi.use_report_block(item)
            assert pi.display_name(item) in block, f"{route}: block does not name {pi.display_name(item)}"
            assert block.count(ENTRY) == _entries(rec), \
                f"{route}: {block.count(ENTRY)} of {_entries(rec)} mapping entries"
        else:
            assert route in places, f"{route}: neither a catalogue item nor a place"
            assert route in SENT, f"{route}: this test does not know what its page sends"
            block = _use_report_block_for(SENT[route])
            assert rec["name"] in block, f"{route}: {SENT[route]!r} does not reach the report"
            assert block.count(ENTRY) == _entries(rec)
    overview = next(r for r in data["instruments"] if r["route"] == "/latent-lab/overview")
    assert _use_report_block_for(KEPT_ADDRESS).count(ENTRY) == _entries(overview)
    assert overview["name"] in _use_report_block_for(KEPT_ADDRESS)


def test_empty_or_unknown_context_yields_nothing():
    from my_app.routes.chat_routes import _use_report_block_for
    assert _use_report_block_for("") == ""
    assert _use_report_block_for("nothing here") == ""
    assert _use_report_block_for("[AKTUELLER KONTEXT]\nAktive Ansicht: no_such_view") == ""
    assert _use_report_block_for("[Kontext: Aktive Seite = /no/such/page]") == ""


def test_place_views_are_not_catalogue_views():
    # A view name in both maps would be served twice; the catalogue wins and
    # the place's copy would be dead.
    from my_app.routes.chat_routes import ITEM_FOR_VIEW
    for place in _record()["places"]:
        for view in place["views"]:
            assert view not in ITEM_FOR_VIEW, f"{place['route']}: view {view} is also a catalogue view"


def test_the_two_pages_with_new_catalogue_text_reach_help():
    """Since 3c30e8d1 the Model Comparison of the Transformers Lab and the
    Tokenizer have a catalogue item. Help on those pages gets the item's own
    text through ITEM_FOR_VIEW and the use report by the item's route; until
    2026-11-08 both views had no row, so Help got the report alone and the
    record's build refused the two routes."""
    from my_app.routes.chat_routes import _item_block_for, _use_report_block_for
    for view, route, shown in (
            ("system_prompt_across_models", "/latent-lab/system-prompt-across-models", "Model Comparison"),
            ("latent_text_lab.tokens", "/latent-lab/tokenization", "Tokenizer")):
        ctx = f"[AKTUELLER KONTEXT]\nAktive Ansicht: {view}"
        own = _item_block_for(ctx)
        assert f"Route: {route}" in own, (view, own[:200])
        report = _use_report_block_for(ctx)
        assert f"{HEADER}{shown} ({route})" in report, (view, report[:200])
    assert all(p["route"] not in ("/latent-lab/system-prompt-across-models", "/latent-lab/tokenization")
               for p in _record()["places"])


def test_lookup_place_returns_the_report():
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    data = _record()
    by_name = {r["name"]: r for r in data["instruments"]}
    # The header names a page the catalogue holds as its surface labels it
    # (platform_items.display_name, 516f9e7d) and a page without a catalogue
    # item by the report's name. The labels stand here as literals, so a
    # display_name that fell back to the id would be caught.
    shown_as = {"Flow": "Flow", "Composable Diffusion": "Composable Diffusion",
                "Overview": "Overview",
                "Model Comparison (Transformers Lab)": "Model Comparison"}
    for name, shown in shown_as.items():
        text = registry.execute("lookup_place", {"place": name})
        rec = by_name[name]
        assert f"{HEADER}{shown} ({rec['route']})" in text, (name, text[:200])
        assert text.count(ENTRY) == _entries(rec), name
    flow = registry.execute("lookup_place", {"place": "Flow"})
    assert flow.startswith("Flow\n\nRoute: /x2x-flow\n\nThis part has no catalogue text of its own.")
    miss = registry.execute("lookup_place", {"place": "a place that is not here"})
    assert "not in this catalogue" in miss
    for name in ("Flow", "Together", "Tokenizer"):
        assert name in miss, f"{name} missing from the miss text"


def test_lookup_scenarios():
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    by_comp = registry.execute("lookup_scenarios", {"competence": "Create 2 Basic"})
    assert re.search(r"^22/S1 — Paper cut-out collage against concept weights in the model", by_comp, re.M), by_comp[:400]
    short = registry.execute("lookup_scenarios", {"duration": "45 min", "limit": 200})
    hits = [ln for ln in short.splitlines() if re.match(r"^\d\d/S\d+ — ", ln)]
    assert hits
    for ln in hits:
        setting = ln.split(" · ")[0]
        assert "45 min" in setting, ln
    overview = registry.execute("lookup_scenarios", {})
    assert "22 Composable Diffusion (/latent-lab/composable-diffusion): 6 scenarios" in overview
    assert len([ln for ln in overview.splitlines() if ln.endswith(" scenarios")]) == 33
    miss = registry.execute("lookup_scenarios", {"query": "zzz-no-such-scenario"})
    assert miss.startswith("No teaching scenario"), miss
    assert "query='zzz-no-such-scenario'" in miss


def test_lookup_scenarios_says_what_the_platform_does_not_hold():
    """A competence no mapping entry reaches is answered with the record's
    `unreached` text per level (the rows without a part of
    docs/ailit/unterstuetzung.tsv), and without the pointer to further
    calls, so the model has the whole answer in one round."""
    from my_app.services.tool_registry import (SCENARIO_NULL_COMPLETE, SCENARIO_NULL_PREFIX,
                                               get_tool_registry)
    from my_app.services import platform_items as pi
    registry = get_tool_registry()
    data = _record()
    unreached = data["unreached"]
    assert pi.USE_REPORTS["unreached"] == unreached
    mapped = {e["competence"] for r in data["instruments"] for cat in ("a", "b")
              for e in r["mapping"][cat]}
    unmapped = [c["code"] for c in data["competences"] if c["code"] not in mapped]
    assert "Engage 4" in unmapped, unmapped
    # Every competence without a mapped scenario has a text for each level.
    for code in unmapped:
        for lv in data["levels"]:
            assert f"{code}|{lv}" in unreached, (code, lv)
    text = registry.execute("lookup_scenarios", {"competence": "Engage 4"})
    assert text.startswith(SCENARIO_NULL_PREFIX) and SCENARIO_NULL_COMPLETE in text
    assert "is mapped to Engage 4." in text
    for lv in data["levels"]:
        assert f"- Engage 4 {lv}: {unreached[f'Engage 4|{lv}']}" in text
    assert "kein Empfehlungssystem" in text
    assert "without a filter" not in text
    one = registry.execute("lookup_scenarios", {"competence": "Engage 4 Advanced"})
    assert f"- Engage 4 Advanced: {unreached['Engage 4|Advanced']}" in one
    assert "- Engage 4 Basic:" not in one
    assert "- Engage 4 Intermediate:" not in one
    # A level no scenario is mapped to and no row of the record reaches: the
    # answer is complete too, with the levels at which the competence is mapped.
    mapped_cells = {(e["competence"], e["level"]) for r in data["instruments"]
                    for cat in ("a", "b") for e in r["mapping"][cat] if e["scenarios"]}
    gaps = [(c["code"], lv) for c in data["competences"] for lv in data["levels"]
            if (c["code"], lv) not in mapped_cells and f"{c['code']}|{lv}" not in unreached
            and any((c["code"], o) in mapped_cells for o in data["levels"])]
    assert gaps
    code, lv = gaps[0]
    gap = registry.execute("lookup_scenarios", {"competence": f"{code} {lv}"})
    assert gap.startswith(SCENARIO_NULL_PREFIX) and SCENARIO_NULL_COMPLETE in gap
    assert f"is mapped to {code} {lv}." in gap
    assert "gives no reason" in gap
    assert "Mapped at the other levels:" in gap
    assert "without a filter" not in gap
    assert gap.rstrip().endswith("Nothing further is to be looked up for this question.")
    # The reports are the source: no row of `unreached` is a cell a scenario is
    # mapped to.
    assert not {tuple(k.split("|")) for k in unreached} & mapped_cells
    # A free-text miss keeps the pointer to the list of instruments and claims
    # no finality.
    miss = registry.execute("lookup_scenarios", {"query": "zzz"})
    assert miss.startswith(SCENARIO_NULL_PREFIX)
    assert SCENARIO_NULL_COMPLETE not in miss
    assert "nothing matches this filter" in miss
    both = registry.execute("lookup_scenarios", {"competence": "Engage 4", "instrument": "flow"})
    assert both.startswith(SCENARIO_NULL_PREFIX) and SCENARIO_NULL_COMPLETE not in both
    assert "none matches these filters together" in both


def test_the_together_prompt_takes_the_null_answer_as_complete():
    """The paragraph on places, scenarios and measures stands in the Help
    prompts only; Together's prompt is the Resona core, so its tool list
    carries the same rule for lookup_scenarios."""
    from my_app.routes.chat_routes import RESONA_CORE_PROMPT
    # Whitespace-normalised: the prompt is hard-wrapped.
    P = " ".join(RESONA_CORE_PROMPT.split())
    assert "lookup_scenarios(" in P
    assert "no other tool is tried for the same question" in P
    assert "without naming the framework or its publishers" in P


def test_read_scenario():
    from my_app.services import platform_items as pi
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    data = _record()
    rec = next(r for r in data["instruments"] if r["number"] == "22")
    text = registry.execute("read_scenario", {"id": "22/S1"})
    assert "Paper cut-out collage against concept weights in the model" in text
    assert "Sequence: (2 × 90 min) Day 1 paper montage and four-run weight/mode series per team" in text
    cell = "Create 2 Basic"
    exp = data["expectations"]["Create 2|Basic"]
    cls = data["classroom"]["Create 2|Basic"]
    assert f"(a) 100 % hit: {cell} — Learner Expectation (p. " in text
    assert f'"{exp}"' in text and f'"{cls}"' in text
    assert rec["mapping"]["beyond"] in text
    assert pi.NO_THRESHOLD in text
    for variant in ("22 S1", "22-S1", "22/s1"):
        assert registry.execute("read_scenario", {"id": variant}) == text, variant
    missing = registry.execute("read_scenario", {"id": "22/S9"})
    for s in rec["scenarios"]:
        assert f"22/{s['id']}" in missing
    nobody = registry.execute("read_scenario", {"id": "99/S1"})
    assert "Composable Diffusion" in nobody and "Flow" in nobody


def test_on_togethers_board_the_scenarios_stand_as_a_list():
    """Together reads a page's scenarios as a list, so the one a proposal
    rests on is opened with read_scenario, and that lays it on the board, the
    one place the educator can read it. Help keeps them in full (2026-11-15)."""
    from my_app.services import platform_items as pi
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    for place, number in (("Stereotype Analysis", "07"), ("Flow", "01"), ("1", "01")):
        rec = _instrument(number)
        assert rec["scenarios"], number
        full = registry.execute("lookup_place", {"place": place})
        listed = registry.execute("lookup_place", {"place": place}, context={"board": True})
        for scen in rec["scenarios"]:
            assert f"{scen['id']} — {scen['title']}" in full, (place, scen["id"])
            assert f"{number}/{scen['id']} — {scen['title']}" in listed, (place, scen["id"])
            opening = pi.scenario_opening(scen)
            assert opening and opening in listed, (place, scen["id"])
            if scen.get("sequence"):
                assert f"Sequence: {scen['sequence']}" in full
                assert f"Sequence: {scen['sequence']}" not in listed, (place, scen["id"])
            if scen.get("uncertainty"):
                assert f"Uncertainty: {scen['uncertainty']}" not in listed, (place, scen["id"])
        assert (f"read_scenario('{number}/S1') gives one in full and lays it on the "
                "board as a card.") in listed
        # The mapping stays whole on both roads.
        assert listed.count(ENTRY) == full.count(ENTRY) == _entries(rec), place
    # The flag is the backend's: a model that passes it gets the full report.
    forged = registry.execute("lookup_place", {"place": "Stereotype Analysis", "_board": True})
    assert forged == registry.execute("lookup_place", {"place": "Stereotype Analysis"})


def test_read_scenario_on_the_board_says_where_the_card_lies():
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    plain = registry.execute("read_scenario", {"id": "07/S1"})
    on_board = registry.execute("read_scenario", {"id": "07/S1"}, context={"board": True})
    line = ("It now lies on the board as a card under its title, with its setting, "
            "text, sequence and subject link in the report's English wording.")
    assert line not in plain
    assert on_board.replace(line + "\n\n", "") == plain


def test_the_opening_is_whole_sentences_of_every_scenario():
    """The list gives each scenario's text up to a sentence end past
    OPENING_MIN, so a short first sentence is followed by what the group
    does; a first sentence past OPENING_MAX is cut at a clause and marked."""
    from my_app.services import platform_items as pi
    for rec in _record()["instruments"]:
        for scen in rec["scenarios"]:
            where = (rec["number"], scen["id"])
            opening = pi.scenario_opening(scen)
            text = " ".join(scen["text"].split())
            assert opening, where
            if opening.endswith(" \u2026"):
                assert text.startswith(opening[:-2]), where
                assert pi.OPENING_MIN <= len(opening) <= pi.OPENING_MAX + 2, where
            else:
                assert text.startswith(opening), where
                assert len(opening) <= pi.OPENING_MAX, where
                assert opening == text or (
                    len(opening) >= pi.OPENING_MIN
                    and opening.rstrip("\"\u201d\u2019)")[-1] in ".!?"), where


def test_the_opening_ends_outside_abbreviations_brackets_and_quotations():
    from my_app.services import platform_items as pi
    head = "x" * pi.OPENING_MIN
    for text, expected in [
        (head + " (one. Two) three. Four.", head + " (one. Two) three."),
        (head + " e.g. Masks and more. Next.", head + " e.g. Masks and more."),
        (head + ' "Stop. Go" said. Next.', head + ' "Stop. Go" said.'),
        (head + " J. Smith wrote. Next.", head + " J. Smith wrote."),
        (head + ' ends "here." Next.', head + ' ends "here."'),
        (head + " in grade 5. Next.", head + " in grade 5."),
    ]:
        assert pi.scenario_opening({"text": text}) == expected, text


def test_together_introduces_a_scenario_before_building_on_it():
    """The rule stands in the shared language of the core, so it holds in
    every situation: an educator with a chosen course is in the workshop
    situation, which never reads the planning block."""
    from my_app.routes.chat_routes import RESONA_CORE_PROMPT, RESONA_PLANNING_BLOCK
    C = " ".join(RESONA_CORE_PROMPT.split())
    assert ("the teaching scenarios of the use reports, which no page of the "
            "platform shows") in C
    assert "comes from the scenario opened with read_scenario" in C
    assert ("its title as the card shows it, said in the language of the "
            "conversation, the instrument it runs on, and what the group does in it") in C
    assert "read_scenario gives one in full and lays it on the board as a card" in C
    assert "no page of the platform shows" not in " ".join(RESONA_PLANNING_BLOCK.split()).lower()


def test_new_tools_in_both_scopes():
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    universal = {t["function"]["name"] for t in registry.get_openai_format(scope=None)}
    resona = {t["function"]["name"] for t in registry.get_openai_format(scope="resona")}
    for name in ("lookup_place", "lookup_scenarios", "read_scenario"):
        assert name in universal and name in resona, name


def _instrument(number: str) -> dict:
    return next(r for r in _record()["instruments"] if r["number"] == number)


def _mapping_blocks(rec: dict) -> dict:
    """The (a) and (b) blocks of section 9, cut as build_use_reports cuts them."""
    s9 = next(s["text"] for s in rec["sections"] if s["number"] == 9)
    a_blk = s9.split("**(a)")[1].split("**(b)")[0] if "**(a)" in s9 else ""
    b_blk = s9.split("**(b)")[1] if "**(b)" in s9 else ""
    return {"a": a_blk, "b": b_blk.split("**Beyond")[0].split("**Non-fits")[0]}


def test_mapping_lines_parse_one_per_bullet():
    """Every bullet of section 9 (a) and (b) is one mapping entry, and every
    entry carries its reason. V 1.0 held 03 Create 1 Basic as a quote without
    a reason; V 1.2 anchors it at S1 and S2 and takes out the (a) entry of
    11 Engage 1 Advanced, the (a) entry of 24 Shape 3 Advanced and the (b)
    entry of 12 Manage 1 Advanced (168 -> 166 (a), 23 -> 22 (b))."""
    data = _record()
    for rec in data["instruments"]:
        for cat, blk in _mapping_blocks(rec).items():
            bullets = [ln for ln in blk.splitlines()
                       if ln.strip().startswith("- ") and ln.strip() not in ("- --", "- —")]
            assert len(bullets) == len(rec["mapping"][cat]), (rec["number"], cat)
            for e in rec["mapping"][cat]:
                assert e["text"], (rec["number"], cat, e["competence"], e["level"])
    rec = _instrument("03")
    create1 = {e["level"]: e for e in rec["mapping"]["a"] if e["competence"] == "Create 1"}
    assert create1["Basic"]["scenarios"] == ["S1", "S2"]
    assert create1["Basic"]["text"].startswith("S1 and S2: ")
    assert create1["Intermediate"]["scenarios"] == ["S2"]
    assert sum(len(r["mapping"]["a"]) for r in data["instruments"]) == 166
    assert sum(len(r["mapping"]["b"]) for r in data["instruments"]) == 22
    cells = {(r["number"], cat, e["competence"], e["level"])
             for r in data["instruments"] for cat in ("a", "b") for e in r["mapping"][cat]}
    for gone in (("11", "a", "Engage 1", "Advanced"), ("24", "a", "Shape 3", "Advanced"),
                 ("12", "b", "Manage 1", "Advanced")):
        assert gone not in cells, gone


def test_no_teacher_training_scenario_counts_as_a_learner_expectation():
    """V 1.2 keeps the scenarios for teacher training and workshops in section
    8 and cites none of them for a Learner Expectation: the framework's
    expectations are the learners'."""
    data = _record()
    training = {(r["number"], s["id"]) for r in data["instruments"] for s in r["scenarios"]
                if re.search(r"\bteacher (?:training|workshop)\b", s["setting"])}
    assert training == {("02", "S3"), ("05", "S2"), ("11", "S3"), ("12", "S4"), ("13", "S6")}
    for r in data["instruments"]:
        for cat in ("a", "b"):
            for e in r["mapping"][cat]:
                for sid in e["scenarios"]:
                    assert (r["number"], sid) not in training, (r["number"], cat, e["competence"], e["level"], sid)


def test_no_scenario_carries_an_age_or_grade():
    """V 1.2 removed every age and grade tag from the scenarios (UCD-489,
    project-lead instruction aa0f8f12): the setting parses to no grades, and
    no setting, text, sequence or subject link names a grade or an age band.
    "age" as a thing a model draws (gender, age, skin) is not a tag."""
    tag = re.compile(r"\bgrades?\s*\d|\bfrom grade\b|\bages?\s*\d|\baged\s*\d|\b\d{1,2}\s*\+"
                     r"|\byears? old\b|\bteen(?:ager)?s?\b|\badults or\b", re.I)
    for r in _record()["instruments"]:
        assert not tag.search(r["help_should_say"]), r["number"]
        for p in r["possibilities"]:
            assert not tag.search(p), (r["number"], p[:80])
        for s in r["scenarios"]:
            assert s["grades"] is None, (r["number"], s["id"], s["grades"])
            for k in ("setting", "title", "text", "sequence", "subject_link", "uncertainty"):
                assert not tag.search(s.get(k) or ""), (r["number"], s["id"], k)


def test_subject_link_after_a_closing_quote():
    s2 = next(s for s in _instrument("31")["scenarios"] if s["id"] == "S2")
    assert s2["subject_link"] == "speech recognition, language identification, confidence."
    assert s2["text"].endswith('"')


def test_canvas_block_carries_section_7():
    """Section 7 reaches the block whole: every bullet, and the closing
    paragraph where a report has one. V 1.0 closed the Canvas section with
    "Not tried: the loop, …"; V 1.2 writes the loop with the direct
    Generation → Media Output wire and has no closing paragraph."""
    from my_app.services import platform_items as pi
    rec = _instrument("04")
    block = pi.use_report_block(pi.place_for_route("/canvas"))
    assert rec["possibilities"]
    assert ("Use possibilities (section 7):\n"
            + "\n".join(f"- {p}" for p in rec["possibilities"])) in block
    assert "(with `Generation → Media Output` so images are collected," in block
    assert rec["possibilities_note"] == "" and "Not tried:" not in block
    for r in _record()["instruments"]:
        if r["possibilities_note"]:
            item = pi.item_for_route(r["route"]) or pi.place_for_route(r["route"])
            assert r["possibilities_note"] in pi.use_report_block(item), r["route"]


def test_lookup_place_by_number_and_german_name():
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    look = lambda q: registry.execute("lookup_place", {"place": q})  # noqa: E731
    assert look("1").startswith("Flow\n\nRoute: /x2x-flow")
    assert look("2").startswith("Together\n\nRoute: /together")
    assert f"{HEADER}Composable Diffusion" in look("22")
    # By a name that ends in a digit (the catalogue's handle since 3c30e8d1),
    # read as a name and not as a report number; and by route.
    assert f"{HEADER}Bias Research 1 (/latent-lab/bias-archaeology)" in look("Bias Research 1")
    assert f"{HEADER}Bias Research 1 (/latent-lab/bias-archaeology)" in look("/latent-lab/bias-archaeology")
    assert f"{HEADER}Voice Comparison (/latent-lab/voices)" in look("Stimmen-Vergleich")
    assert f"{HEADER}Overview (/latent-lab/overview)" in look("Überblick")
    assert f"{HEADER}Interception Scope" in look("Wirkungsvergleich")


def test_lookup_scenarios_arguments():
    from my_app.services.tool_registry import get_tool_registry
    registry = get_tool_registry()
    run = lambda a: registry.execute("lookup_scenarios", a)  # noqa: E731
    unknown = run({"competence": "Engage 9"})
    assert unknown == ("'Engage 9' is not a competence of the framework; the competences are "
                       "Engage 1–7, Create 1–4, Manage 1–4, Shape 1–4, optionally with a level "
                       "Basic / Intermediate / Advanced.")
    assert run({"competence": ["Engage 2"]}) == "competence must be a text, not a list."
    assert run({"instrument": 22}) == run({"instrument": "22"})
    assert run({"instrument": 22}).startswith("22/S1 — ")
    nonformal = run({"form": "non-formal", "limit": 500})
    assert nonformal.startswith(("0", "1", "2", "3"))
    for variant in ("nonformal", "non formal", "Non-Formal"):
        assert run({"form": variant, "limit": 500}) == nonformal, variant
    assert run({"form": "formal", "limit": 500}) != nonformal


def test_multi_line_context_reaches_the_flow_report():
    from my_app.routes.chat_routes import _use_report_block_for
    block = _use_report_block_for("[AKTUELLER KONTEXT]\nAktive Ansicht: x2x_flow\nSchritt: 2\nPrompt: ein Haus")
    assert f"{HEADER}Flow (/x2x-flow)" in block


def test_every_block_carries_the_handbook_description_and_not_sections_1_to_4():
    """Since 2026-11-28 (UCD-489) what Help and Together know of what a page
    is and does is the approved teachers' handbook's description of it
    (place_descriptions.json), in place of the report's first-person sections
    1 to 3 (2026-11-14 to 2026-11-28). Sections 5 to 9 still reach the agents;
    section 4 and the session line record the circumstances of the run and
    stay out, and so do 1 to 3 now."""
    from my_app.services import platform_items as pi
    for rec in _record()["instruments"]:
        route = rec["route"]
        numbers = [s["number"] for s in rec["sections"]]
        assert numbers == [1, 2, 3, 5, 6, 7, 8, 9], f"{route}: sections {numbers}"
        item = pi.item_for_route(route) or pi.place_for_route(route)
        assert item, f"{route}: neither a catalogue item nor a place"
        block = pi.use_report_block(item)
        desc = pi.place_description_for_route(route)
        assert desc, f"{route}: no handbook description"
        assert ("Description of the page in the teachers' handbook:\n"
                + desc["text"].strip()) in block, f"{route}: the description does not reach the block"
        for n in (1, 2, 3, 4):
            assert f"(section {n})" not in block, f"{route}: section {n} in the block"


def _redirects() -> dict:
    """Old address -> the address the router sends it to, chains followed
    (/silly-parrot -> /cover-band -> /latent-lab/re-enactment)."""
    text = (REPO / "public/ai4artsed-frontend/src/router/index.ts").read_text(encoding="utf-8")
    pairs = dict(re.findall(r"path:\s*'([^']+)',\s*redirect:\s*'([^']+)'", text))
    out = {}
    for start in pairs:
        target, seen = pairs[start], {start}
        while target in pairs and target not in seen:
            seen.add(target)
            target = pairs[target]
        out[start] = target
    return out


def test_help_reaches_the_handbook_description_by_route_view_and_redirect():
    """The handbook's description reaches Help on the road Help takes: by the
    route a page reports, by the view the five places without a catalogue
    item send, and through an old address the router redirects onto a page
    (/cover-band -> /latent-lab/re-enactment). The page entries of the former
    trashy_interface_reference.txt (PAGE_ENTRIES) are gone with it; the file
    is archived in docs/archive/legacy_manuals/."""
    import my_app.routes.chat_routes as cr
    from my_app.services import platform_items as pi
    assert not hasattr(cr, "PAGE_ENTRIES") and not hasattr(cr, "INTERFACE_REFERENCE")
    marker = "Description of the page in the teachers' handbook:"
    for rec in _record()["instruments"]:
        block = cr._use_report_block_for(f"[Kontext: Aktive Seite = {rec['route']}]")
        assert marker in block, f"{rec['route']}: no description by route"
    for place in _record()["places"]:
        for view in place.get("views") or []:
            block = cr._use_report_block_for(f"[AKTUELLER KONTEXT]\nAktive Ansicht: {view}")
            assert marker in block, f"{view}: no description by view"
    reached = 0
    for old, target in _redirects().items():
        if pi.report_for_route(target):
            assert pi.place_description_for_route(target), f"{old} -> {target}: no description"
            reached += 1
    assert reached, "no redirect lands on a page with a use report"


def test_every_reference_section_has_an_id_and_every_id_a_section():
    """lookup_reference offers the sections the parser finds in
    knowledge/agent_reference.md, which build_agent_reference.py writes from
    the handbook, one `<!-- section:<id> -->` per section. The enum is exactly
    the build's section list; the ids of the former trashy file are gone."""
    sys.path.insert(0, str(REPO / "devserver/scripts"))
    import build_agent_reference as bar
    from my_app.services.tool_registry import AGENT_REFERENCE_PATH, _parse_sections, get_tool_registry
    sections = _parse_sections(AGENT_REFERENCE_PATH)
    assert list(sections) == [s[0] for s in bar.SECTIONS]
    assert all(body.startswith("## ") for body in sections.values())
    schema = get_tool_registry()._tools["lookup_reference"]["schema"]["function"]
    enum = schema["parameters"]["properties"]["section"]["enum"]
    assert set(enum) == set(sections)
    for gone in ("text_mode", "circularity", "was_wie_principle", "faq", "platform_news"):
        assert gone not in sections
