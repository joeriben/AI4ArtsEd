"""Together kept with the place, not the browser (2026-12-08).

The conversation a place or an account has open (resona_journal.current and
the owner's pointer), the notes kept per owner and taken over from the device
files (resona_memory.remember_for, load_for), the stage kept on the server
(routes/resona_routes.py, /journal/<id>/board), and everything going with a
deleted conversation, course or account.
"""
import pytest
from flask import Flask

import config
from my_app.services import evidence_duty, flow_board_store, resona_journal, resona_memory
from my_app.services import research_retention as rr
from my_app.services import scene_document_space
from my_app.services.run_scope import owner_of

COURSE_STAMP = "2026-11-30T08:00:00+00:00"
PLACE_SCOPE = {"user_id": -7, "user_stamp": "2026-12-01T09:00:00+00:00", "role": "participant",
               "course_id": 3, "course_stamp": COURSE_STAMP, "place_id": 7}
OTHER_PLACE_SCOPE = {**PLACE_SCOPE, "user_id": -8, "user_stamp": "2026-12-01T09:05:00+00:00",
                     "place_id": 8}
OTHER_COURSE_SCOPE = {**PLACE_SCOPE, "user_id": -9, "user_stamp": "2026-12-02T10:00:00+00:00",
                      "course_id": 4, "course_stamp": "2026-11-29T08:00:00+00:00", "place_id": 9}
LEADER_SCOPE = {"user_id": 2, "user_stamp": "2026-10-01T00:00:00+00:00", "role": "educator",
                "course_id": 3, "course_stamp": COURSE_STAMP, "place_id": None}
LEADER_OWN_USE_SCOPE = {**LEADER_SCOPE, "course_id": None, "course_stamp": None}
PLACE = owner_of(PLACE_SCOPE)
OTHER_PLACE = owner_of(OTHER_PLACE_SCOPE)
LEADER = owner_of(LEADER_SCOPE)


@pytest.fixture
def stores(tmp_path, monkeypatch):
    monkeypatch.setattr(resona_journal, "STORAGE_DIR", tmp_path / "resona_journal")
    monkeypatch.setattr(resona_memory, "STORAGE_DIR", tmp_path / "resona_memory")
    monkeypatch.setattr(evidence_duty, "LEDGER_STORAGE_DIR", tmp_path / "resona_ledger")
    monkeypatch.setattr(scene_document_space, "SCENE_DOCUMENTS_DIR", tmp_path / "scene_documents")
    monkeypatch.setattr(config, "RESEARCH_DATA_RETENTION", rr.RETENTION_PERMANENT)
    monkeypatch.setattr(flow_board_store, "_DROPPED_OWNERS", set())
    monkeypatch.setattr(flow_board_store, "_DROPPED_COURSES", set())
    monkeypatch.setattr(flow_board_store, "_DROPPED_DIRS", set())
    return tmp_path


def _current(scope, device, hint=None):
    return resona_journal.current(owner_of(scope), device, owner_scope=scope,
                                  place_id=scope.get("place_id"), hint=hint)


def _say(journal_id, text="Wir bauen einen Trickfilm."):
    resona_journal.append_dialog_batch(journal_id, [("user", text)], device_id="any")


def _contents(records):
    return [r["content"] for r in records]


# --- the conversation an owner has open -----------------------------------------
def test_a_place_finds_its_conversation_on_every_device(stores):
    first = _current(PLACE_SCOPE, "browserA_2026-12-08")
    assert first["created"] is True
    again = _current(PLACE_SCOPE, "browserB_2026-12-09")
    assert again["created"] is False and again["journal_id"] == first["journal_id"]
    other = _current(OTHER_PLACE_SCOPE, "browserA_2026-12-08")
    assert other["created"] is True and other["journal_id"] != first["journal_id"]


def test_the_first_visit_prefers_a_conversation_worked_in(stores):
    """Device A worked; device B opened Together later and left it empty."""
    worked = resona_journal.ensure("A_2026-12-08", owner_scope=PLACE_SCOPE)["journal_id"]
    _say(worked)
    resona_journal.ensure("B_2026-12-08", owner_scope=PLACE_SCOPE)
    assert _current(PLACE_SCOPE, "C_2026-12-09")["journal_id"] == worked


def test_the_first_visit_takes_the_conversation_the_device_had_open(stores):
    older = resona_journal.ensure("A_2026-12-08", owner_scope=PLACE_SCOPE)["journal_id"]
    _say(older)
    newer = resona_journal.new_journal("A_2026-12-08", owner_scope=PLACE_SCOPE)["journal_id"]
    _say(newer)
    foreign = resona_journal.ensure("Z_2026-12-08", owner_scope=OTHER_PLACE_SCOPE)["journal_id"]
    # Another owner's conversation named as the hint is passed over.
    assert _current(OTHER_PLACE_SCOPE, "Z_2026-12-08", hint=older)["journal_id"] == foreign
    assert _current(PLACE_SCOPE, "A_2026-12-08", hint=older)["journal_id"] == older
    # From then on the pointer decides, not a hint.
    assert _current(PLACE_SCOPE, "A_2026-12-08", hint=newer)["journal_id"] == older


def test_a_deleted_conversation_is_followed_by_a_new_one(stores):
    first = _current(PLACE_SCOPE, "A_2026-12-08")["journal_id"]
    _say(first)
    second = resona_journal.new_journal("A_2026-12-08", owner_scope=PLACE_SCOPE,
                                        owner=PLACE)["journal_id"]
    assert _current(PLACE_SCOPE, "B_2026-12-08")["journal_id"] == second
    assert resona_journal.discard(second)[0] is True
    after = _current(PLACE_SCOPE, "B_2026-12-08")
    # An older conversation is not reopened in its place.
    assert after["created"] is True and after["journal_id"] not in (first, second)


def test_an_id_is_not_handed_out_again(stores):
    made = resona_journal.new_journal("A_2026-12-08", owner_scope=PLACE_SCOPE, owner=PLACE)
    resona_journal.discard(made["journal_id"])
    again = resona_journal.new_journal("A_2026-12-08", owner_scope=PLACE_SCOPE, owner=PLACE)
    assert again["journal_id"] != made["journal_id"]
    assert resona_journal.owning_device(again["journal_id"]) == "A_2026-12-08"


def test_a_place_finds_what_it_recorded_under_its_old_account(stores):
    """Before 2026-12-01 a place recorded the account it had then."""
    old_scope = {"user_id": 55, "user_stamp": "2026-11-20T00:00:00+00:00",
                 "role": "participant", "course_id": 3, "course_stamp": COURSE_STAMP,
                 "place_id": 7}
    old = resona_journal.ensure("A_2026-11-30", owner_scope=old_scope)["journal_id"]
    _say(old)
    assert _current(PLACE_SCOPE, "B_2026-12-08")["journal_id"] == old
    assert _current(OTHER_PLACE_SCOPE, "B_2026-12-08")["journal_id"] != old


def test_a_conversation_about_to_be_swept_is_not_continued(stores, monkeypatch):
    doomed = _current(PLACE_SCOPE, "A_2026-12-08")["journal_id"]
    monkeypatch.setattr(rr, "ends_soon",
                        lambda record, now=None: record.get("journal_id") == doomed)
    assert _current(PLACE_SCOPE, "A_2026-12-08")["journal_id"] != doomed


def test_nothing_is_kept_for_a_deleted_owner(stores):
    flow_board_store.drop_owned([(PLACE["owner_id"], PLACE["owner_stamp"])])
    with pytest.raises(resona_journal.OwnerGone):
        _current(PLACE_SCOPE, "A_2026-12-08")
    with pytest.raises(resona_journal.OwnerGone):
        resona_journal.new_journal("A_2026-12-08", owner_scope=PLACE_SCOPE, owner=PLACE)
    assert resona_memory.remember_for(PLACE, "goal", "x").startswith("Error")


# --- notes ---------------------------------------------------------------------
def test_notes_come_back_on_another_device_and_stay_with_their_owner(stores):
    journal = _current(PLACE_SCOPE, "A_2026-12-08")["journal_id"]
    said = resona_memory.remember_for(PLACE, "goal", "Stop-Motion zu den Jahreszeiten",
                                      journal_id=journal, safety_level="kids", place_id=7)
    assert said == "Remembered (goal)."
    assert _contents(resona_memory.load_for(PLACE, 7)) == ["Stop-Motion zu den Jahreszeiten"]
    assert resona_memory.load_for(OTHER_PLACE, 8) == []
    assert "Stop-Motion" in resona_memory.recall_for(PLACE, "stop-motion", level="kids", place_id=7)
    assert resona_memory.recall_for(OTHER_PLACE, "stop-motion", level="kids").startswith("No memory")


def test_todays_notes_are_taken_over_from_the_device_files(stores):
    mine = resona_journal.ensure("A_2026-12-08", owner_scope=PLACE_SCOPE)["journal_id"]
    foreign = resona_journal.ensure("Z_2026-12-08", owner_scope=OTHER_PLACE_SCOPE)["journal_id"]
    resona_memory.remember("A_2026-12-08", "goal", "mine, first", journal_id=mine)
    resona_memory.remember("A_2026-12-08", "note", "another place's", journal_id=foreign)
    resona_memory.remember("A_2026-12-08", "note", "made outside any conversation")
    # Made while the journal was paused, on a device the journal does not list.
    resona_memory.remember("C_2026-12-09", "milestone", "mine, second", journal_id=mine)

    assert _contents(resona_memory.load_for(PLACE, 7)) == ["mine, first", "mine, second"]
    left = _contents(resona_memory.load_all("A_2026-12-08"))
    assert left == ["another place's", "made outside any conversation"]
    assert resona_memory.load_all("C_2026-12-09") == []
    # Taken over once: the owner file marks it.
    resona_memory.remember("A_2026-12-08", "note", "written by the old path", journal_id=mine)
    assert _contents(resona_memory.load_for(PLACE, 7)) == ["mine, first", "mine, second"]


def test_a_failed_write_takes_nothing_from_the_device_files(stores, monkeypatch):
    mine = resona_journal.ensure("A_2026-12-08", owner_scope=PLACE_SCOPE)["journal_id"]
    resona_memory.remember("A_2026-12-08", "goal", "mine", journal_id=mine)

    def refuse(path, data):
        raise OSError("disk full")
    written = resona_memory._write_json
    monkeypatch.setattr(resona_memory, "_write_json", refuse)
    assert resona_memory.load_for(PLACE, 7) == []
    monkeypatch.setattr(resona_memory, "_write_json", written)
    assert _contents(resona_memory.load_all("A_2026-12-08")) == ["mine"]
    # Asked again, the take-over runs and finds the note.
    assert _contents(resona_memory.load_for(PLACE, 7)) == ["mine"]


def test_a_place_reads_what_its_leader_planned_in_the_course(stores):
    planned = _current(LEADER_SCOPE, "L_2026-12-07")["journal_id"]
    resona_memory.remember_for(LEADER, "goal", "Thema Jahreszeiten", journal_id=planned,
                               safety_level="kids")
    resona_memory.remember_for(owner_of(LEADER_OWN_USE_SCOPE), "note", "own use",
                               safety_level="kids")
    journal = _current(PLACE_SCOPE, "A_2026-12-08")["journal_id"]
    resona_memory.remember_for(PLACE, "milestone", "Storyboard fertig", journal_id=journal,
                               safety_level="kids", place_id=7)
    assert _contents(resona_memory.load_for(PLACE, 7)) == ["Thema Jahreszeiten", "Storyboard fertig"]
    assert _contents(resona_memory.load_for(owner_of(OTHER_COURSE_SCOPE), 9)) == []
    assert _contents(resona_memory.load_for(LEADER)) == ["Thema Jahreszeiten"]


# --- deletion ------------------------------------------------------------------
def test_a_deleted_conversation_takes_its_notes_and_its_stage(stores):
    journal = _current(PLACE_SCOPE, "A_2026-12-08")["journal_id"]
    resona_memory.remember_for(PLACE, "goal", "kept with the place", journal_id=journal,
                               place_id=7)
    resona_memory.remember("A_2026-12-08", "note", "a copy left on the device",
                           journal_id=journal)
    board_dir = resona_journal.board_dir(journal)
    assert flow_board_store.save_at(board_dir, PLACE, {"placements": {}}, 0, "kids",
                                    stamped=False)[0] == flow_board_store.SAVED
    removed, forgotten = resona_journal.discard(journal)
    assert removed is True and forgotten == 2
    assert resona_memory.load_for(PLACE, 7) == []
    assert resona_memory.load_all("A_2026-12-08") == []
    assert not board_dir.exists()
    # A save of the stage still under way is not written again.
    assert flow_board_store.save_at(board_dir, PLACE, {"placements": {}}, 1, "kids",
                                    stamped=False)[0] == flow_board_store.GONE
    assert not board_dir.exists()


def test_the_sweep_takes_the_stage_and_leaves_the_notes(stores):
    journal = _current(PLACE_SCOPE, "A_2026-12-08")["journal_id"]
    resona_memory.remember_for(PLACE, "goal", "bleibt", journal_id=journal, place_id=7)
    board_dir = resona_journal.board_dir(journal)
    flow_board_store.save_at(board_dir, PLACE, {"placements": {}}, 0, "kids", stamped=False)
    assert resona_journal.delete(journal) is True
    assert not board_dir.exists()
    assert _contents(resona_memory.load_for(PLACE, 7)) == ["bleibt"]


def test_a_deleted_course_and_account_take_their_conversations_and_notes(stores):
    def keep(scope, device, text):
        journal = _current(scope, device)["journal_id"]
        resona_memory.remember_for(owner_of(scope), "note", text, journal_id=journal,
                                   place_id=scope.get("place_id"))
        return journal

    place = keep(PLACE_SCOPE, "A_2026-12-08", "place")
    leader = keep(LEADER_SCOPE, "L_2026-12-08", "leader in course")
    own_use = keep(LEADER_OWN_USE_SCOPE, "L_2026-12-08", "leader own use")
    elsewhere = keep(OTHER_COURSE_SCOPE, "E_2026-12-08", "other course")

    gone = [(PLACE["owner_id"], PLACE["owner_stamp"])]
    flow_board_store.drop_owned(gone)
    flow_board_store.drop_in_course(3, COURSE_STAMP)
    assert resona_journal.drop_owned(gone) >= 0
    assert resona_journal.drop_in_course(3, COURSE_STAMP) >= 0
    assert resona_memory.drop_owned(gone) >= 0
    assert resona_memory.drop_in_course(3, COURSE_STAMP) >= 0

    assert not resona_journal.journal_exists(place)
    assert not resona_journal.journal_exists(leader)
    assert resona_journal.journal_exists(own_use) and resona_journal.journal_exists(elsewhere)
    assert resona_memory.load_for(LEADER) == []
    assert _contents(resona_memory.load_for(owner_of(LEADER_OWN_USE_SCOPE))) == ["leader own use"]
    assert _contents(resona_memory.load_for(owner_of(OTHER_COURSE_SCOPE), 9)) == ["other course"]

    # The account of the leader goes as well.
    account = [(LEADER["owner_id"], LEADER["owner_stamp"])]
    flow_board_store.drop_owned(account)
    resona_journal.drop_owned(account)
    resona_memory.drop_owned(account)
    assert not resona_journal.journal_exists(own_use)
    assert resona_memory.load_for(owner_of(LEADER_OWN_USE_SCOPE)) == []
    assert _contents(resona_memory.load_for(owner_of(OTHER_COURSE_SCOPE), 9)) == ["other course"]


# --- the routes ----------------------------------------------------------------
@pytest.fixture
def client(stores, monkeypatch):
    from my_app.routes import resona_routes
    holder = {"scope": dict(PLACE_SCOPE)}
    monkeypatch.setattr(resona_routes, "current_owner_scope", lambda: holder["scope"])
    monkeypatch.setattr(resona_routes, "resolve_safety_level", lambda: "kids")
    monkeypatch.setattr(resona_routes, "can_mutate_scope", lambda scope: True)
    app = Flask(__name__)
    app.register_blueprint(resona_routes.resona_bp)
    return app.test_client(), holder


def _ensure(http, device="A_2026-12-08", **extra):
    return http.post("/api/resona/journal/ensure", json={"device_id": device, **extra})


def test_the_stage_route(client):
    http, holder = client
    journal = _ensure(http).get_json()["journal_id"]
    assert _ensure(http, "B_2026-12-09").get_json()["journal_id"] == journal
    url = f"/api/resona/journal/{journal}/board"
    first = http.get(url).get_json()
    token = first["owner"]
    assert first == {"board": None, "revision": 0, "held": False, "owner": token}
    stage = {"placements": {"m1": {"x": 1}}, "turnCounter": 3}
    r = http.put(url, json={"board": stage, "revision": 0, "owner": token, "window": "w1", "seq": 1})
    assert r.status_code == 200 and r.get_json() == {"revision": 1, "owner": token}
    assert http.get(url).get_json()["board"] == stage
    r = http.put(url, json={"board": {}, "revision": 0, "owner": token, "window": "w2", "seq": 1})
    assert r.status_code == 409 and r.get_json() == {"error": "stale", "revision": 1}

    # Another place's session reads and writes no stage of this conversation.
    holder["scope"] = dict(OTHER_PLACE_SCOPE)
    assert http.get(url).status_code == 403
    assert http.put(url, json={"board": {}, "revision": 1, "owner": token}).status_code == 403
    holder["scope"] = None
    assert http.get(url).status_code == 401
    holder["scope"] = dict(PLACE_SCOPE)

    # Deleted: the stage goes, a late save is refused, the next visit begins anew.
    assert http.delete(f"/api/resona/journal/{journal}").status_code == 200
    assert http.get(url).status_code == 410
    r = http.put(url, json={"board": stage, "revision": 1, "owner": token, "window": "w1", "seq": 2})
    assert r.status_code == 410
    fresh = _ensure(http).get_json()
    assert fresh["created"] is True and fresh["journal_id"] != journal
    fresh_url = f"/api/resona/journal/{fresh['journal_id']}/board"
    r = http.put(fresh_url, json={"board": stage, "revision": 0, "owner": token})
    assert r.status_code == 409 and r.get_json() == {"error": "moved"}


def test_ensure_and_new_answer_gone_for_a_deleted_owner(client):
    http, _holder = client
    assert _ensure(http).status_code == 200
    flow_board_store.drop_owned([(PLACE["owner_id"], PLACE["owner_stamp"])])
    assert _ensure(http).status_code == 410
    assert http.post("/api/resona/journal/new",
                     json={"device_id": "A_2026-12-08"}).status_code == 410


def test_new_conversation_becomes_the_open_one(client):
    http, _holder = client
    first = _ensure(http).get_json()["journal_id"]
    made = http.post("/api/resona/journal/new", json={"device_id": "B_2026-12-08"}).get_json()
    assert made["journal_id"] != first
    assert _ensure(http, "C_2026-12-09").get_json()["journal_id"] == made["journal_id"]


def test_without_an_account_the_journal_is_named_after_the_device(client):
    http, holder = client
    holder["scope"] = None
    assert _ensure(http, "A_2026-12-08").get_json()["journal_id"] == "A_2026-12-08"
