"""The 3D window of the flow: what a request may carry, what an answer may
change, and the checks one turn passes (services/scene3d.py,
routes/scene3d_routes.py)."""
import json
import threading
import time

import pytest
from flask import Flask

from my_app.routes import scene3d_routes
from my_app.services import generation_abort, scene3d, scene3d_parts
from my_app.services.safety_gate import Verdict

OWN = [{"id": "own1", "kind": "picture", "what": "a fox of light"}]
OFFERED = [{"id": "wooden_ladder", "folder": "tools/garden", "what": "wooden stepladder", "size": [0.96, 0.5, 1.34]},
           {"id": "wooden_axe", "folder": "tools/hand", "what": "axe", "size": [0.2, 0.05, 0.7]},
           {"id": "pliers", "folder": "tools/hand", "what": "pliers", "size": [0.06, 0.02, 0.2]}]


LOOK = {"color": "#884422"}
BOARD = {"name": "Board", "look": LOOK, "solids": [{"solid": "box", "size": [1, 0.1, 1]}]}


def scene():
    return {
        "things": [
            {"id": "1", "name": "Cabinet", "from": [-1, 0, -1], "to": [0, 1.9, -0.5], "front": [0, 1],
             "parts": [{"id": "1.4", "name": "Drawer 3", "from": [-1, 0.4, -1], "to": [0, 0.6, -0.5]}]},
            {"id": "2", "name": "Watering can", "from": [0, 0, 1], "to": [0.2, 0.2, 1.4], "front": [0, 1]},
        ],
        "viewer": {"right": [1, 0], "toward": [0, 1]},
        "light": {"direction": 38, "height": 46},
    }


def change(raw):
    return scene3d.read_change(raw, scene3d.read_scene(scene()), OFFERED)


@pytest.mark.parametrize("raw, expected", [
    (None, None),
    ({"do": "undo", "id": "1"}, {"do": "undo"}),
    ({"do": "list", "what": "x"}, {"do": "list"}),
    ({"do": "add", "what": "wooden_ladder", "x": 1, "z": 0.5},
     {"do": "add", "what": "wooden_ladder", "x": 1.0, "z": 0.5}),
    ({"do": "add", "what": "wooden_ladder", "on": "1"}, {"do": "add", "what": "wooden_ladder", "on": "1"}),
    ({"do": "add", "what": "wooden_ladder"}, {"do": "add", "what": "wooden_ladder"}),
    ({"do": "add", "what": "wooden_ladder", "on": "1", "x": -0.5, "z": -0.7},
     {"do": "add", "what": "wooden_ladder", "on": "1", "x": -0.5, "z": -0.7}),
    ({"do": "add", "what": "wooden_ladder", "beside": "2"},
     {"do": "add", "what": "wooden_ladder", "beside": "2", "side": "right"}),
    ({"do": "place", "id": "2", "beside": "1", "side": "behind"},
     {"do": "place", "id": "2", "beside": "1", "side": "behind"}),
    ({"do": "place", "id": "2", "x": 1, "z": 0}, {"do": "place", "id": "2", "x": 1.0, "z": 0.0}),
    ({"do": "put_on", "id": 2, "on": 1}, {"do": "put_on", "id": "2", "on": "1"}),
    ({"do": "move", "id": "1.4", "by": [0, 0, 0.2]}, {"do": "move", "id": "1.4", "by": [0.0, 0.0, 0.2]}),
    ({"do": "size", "id": "2", "factor": 2}, {"do": "size", "id": "2", "factor": [2.0, 2.0, 2.0]}),
    ({"do": "turn", "id": "2", "degrees": 90, "why": "x"}, {"do": "turn", "id": "2", "degrees": 90.0}),
    ({"do": "remove", "id": ["1", "2", 2]}, {"do": "remove", "id": ["1", "2"]}),
    ({"do": "move", "id": ["1", "1.4"], "by": [0, 0, 1]}, {"do": "move", "id": "1", "by": [0.0, 0.0, 1.0]}),
    ({"do": "build", "name": " Table ", "parts": [BOARD], "beside": "1", "side": "left"},
     {"do": "build", "name": "Table", "parts": [BOARD], "beside": "1", "side": "left"}),
    ({"do": "alter", "id": "1", "parts": [BOARD | {"instead_of": "1.4"}], "without": ["1.4"], "name": "Box"},
     {"do": "alter", "id": "1", "parts": [BOARD | {"instead_of": "1.4"}], "without": ["1.4"], "name": "Box"}),
    ({"do": "alter", "id": "2", "parts": [BOARD | {"instead_of": "2"}]},
     {"do": "alter", "id": "2", "parts": [BOARD | {"instead_of": "2"}]}),
])
def test_a_change_keeps_what_the_window_carries_out(raw, expected):
    assert change(raw) == expected


@pytest.mark.parametrize("raw", [
    [{"do": "undo"}],
    {"do": "paint", "id": "1"},
    {"do": "add", "what": "grand_piano", "x": 0, "z": 0},
    {"do": "add", "what": "wooden_ladder", "x": 99, "z": 0},
    {"do": "place", "id": "2"},
    {"do": "place", "id": "2", "beside": "2"},
    {"do": "place", "id": "2", "beside": "1", "side": "under"},
    {"do": "move", "id": "9", "by": [0, 0, 1]},
    {"do": "move", "id": "1", "by": [0, 0, float("nan")]},
    {"do": "move", "id": "1", "by": [0, 0, 500]},
    {"do": "put_on", "id": "1.4", "on": "2"},
    {"do": "put_on", "id": "1", "on": "1"},
    {"do": "put_on", "id": "2", "on": "1", "x": 0.3, "z": -0.7},
    {"do": "add", "what": ["wooden_ladder"]},
    {"do": "add", "what": {"id": "wooden_ladder"}},
    {"do": "move", "id": [["1"]], "by": [0, 0, 1]},
    {"do": "put_on", "id": ["1"], "on": "2"},
    {"do": "place", "id": "2", "beside": "1", "side": ["left"]},
    {"do": "turn", "id": "1", "degrees": 10 ** 400},
    {"do": "size", "id": "1", "factor": 0},
    {"do": "turn", "id": "1", "degrees": 90, "axis": [0, 0, 0]},
    {"do": "remove", "id": []},
    {"do": "build", "name": "Table", "parts": []},
    {"do": "build", "name": " ", "parts": [BOARD]},
    {"do": "build", "name": "Table", "parts": [BOARD | {"name": None}]},
    {"do": "build", "name": "Table", "parts": [BOARD | {"look": {"color": "brown"}}]},
    {"do": "alter", "id": "1"},
    {"do": "alter", "id": "1", "parts": [BOARD | {"instead_of": "2"}]},
    {"do": "alter", "id": "1", "without": ["1.9"]},
])
def test_anything_else_is_no_change(raw):
    with pytest.raises(scene3d.UnreadableAnswer):
        change(raw)


@pytest.mark.parametrize("solid", [
    {"solid": "box", "size": [1, 2, 0.5], "round": 0.05},
    {"solid": "cylinder", "radius": [0.2, 0], "height": 1.0},
    {"solid": "ball", "size": [1, 1, 1]},
    {"solid": "ring", "radius": 0.5, "rod": 0.02, "arc": 180.0},
    {"solid": "turned", "profile": [[0.1, 0], [0.2, 0.5]], "curved": True},
    {"solid": "cut", "outline": [[0, 0], [1, 0], [1, 1]], "holes": [[[0.6, 0.1], [0.8, 0.1], [0.8, 0.3]]], "depth": 0.1},
    {"solid": "bent", "path": [[0, 0, 0], [0, 1, 0], [1, 1, 0], [1, 0, 0]], "radius": [0.1, 0.05], "closed": True},
])
def test_every_solid_is_read_as_it_is_written(solid):
    given = solid | {"at": [0, 1, 0], "turn": [90, 0, 0], "look": LOOK | {"grain": "wood", "glow": 0.5},
                     "copies": [{"count": 3, "by": [0, 0, 1]}, {"count": 2, "about": [0, 1], "degrees": 90}],
                     "mirror": "xz"}
    made = scene3d_parts.read_make({"look": LOOK, "solids": [given]}, "part")
    assert made["solids"] == [given]
    assert scene3d_parts.how_many(made["solids"]) == 24


@pytest.mark.parametrize("wrong, word", [
    ({"solid": "cube", "size": [1, 1, 1]}, "solid names none"),
    ({"solid": "box", "size": [1, 1]}, "size"),
    ({"solid": "box", "size": [1, 0, 1]}, "size"),
    ({"solid": "ball", "size": [1, 1, 99]}, "size"),
    ({"solid": "cylinder", "radius": [0, 0], "height": 1}, "both ends"),
    ({"solid": "turned", "profile": [[0.1, 0], [0.1, 0]]}, "different points"),
    ({"solid": "turned", "profile": [[-0.1, 0], [0.1, 1]]}, "radii from 0"),
    ({"solid": "cut", "outline": [[0, 0], [1, 0], [0, 0]], "depth": 0.1}, "outline"),
    ({"solid": "bent", "path": [[0, 0, 0]], "radius": 0.1}, "path"),
    ({"solid": "bent", "path": [[0, 0, 0], [0, 1, 0]], "radius": 10 ** 400}, "radius"),
    ({"solid": "ball", "size": [1, 1, 1], "mirror": "y"}, "mirror"),
    ({"solid": "ball", "size": [1, 1, 1], "copies": [{"count": 60, "by": [1, 0, 0]}] * 2}, "3600 solids"),
])
def test_a_description_that_is_none_says_what_is_wrong_with_it(wrong, word):
    with pytest.raises(scene3d.UnreadableAnswer, match=word):
        change({"do": "build", "name": "Thing", "parts": [{"name": "Part", "look": LOOK, "solids": [wrong]}]})


def test_what_was_built_comes_back_to_the_model_and_nothing_beside_it():
    given = scene()
    given["things"][0]["parts"][0] |= {"built": BOARD | {"name": "Somebody, Some Street 5"},
                                       "own": {"from": [0, 0, 0], "to": [1, 1, 1]}}
    part = scene3d.read_scene(given)["things"][0]["parts"][0]
    assert part["built"] == {"look": LOOK, "solids": BOARD["solids"]}
    assert part["own"]["to"] == [1.0, 1.0, 1.0]


@pytest.mark.parametrize("spoil", [
    lambda s: s.pop("viewer"),
    lambda s: s.update(things="none"),
    lambda s: s["things"][0].update(to=[1, 2]),
    lambda s: s["things"][0].update(name=None),
    lambda s: s["things"][0]["parts"].append("x"),
    lambda s: s["light"].update(height=float("inf")),
    lambda s: s["light"].update(height=10 ** 400),
    lambda s: s["things"][0].update(id="Somebody, Some Street 5"),
    lambda s: s["things"][0]["parts"][0].update(id=["1.4"]),
    lambda s: s["things"][0]["parts"][0].update(built={"look": LOOK, "solids": "Some Street 5"}),
    lambda s: s["things"][0].update(own=[0, 1]),
    lambda s: s["things"][0].update(flat="Some Street 5"),
])
def test_a_scene_that_is_none_is_refused(spoil):
    broken = scene()
    spoil(broken)
    with pytest.raises(scene3d.BadRequest):
        scene3d.read_scene(broken)


def _model(monkeypatch, *contents):
    """The model answers with these, in order; what it was sent is returned."""
    sent = []
    left = list(contents)

    def call(messages, **kwargs):
        sent.append({"messages": [dict(m) for m in messages], **kwargs})
        return {"content": left.pop(0), "thinking": None, "model_used": "test"}

    monkeypatch.setattr("my_app.routes.chat_routes.call_chat_helper", call)
    monkeypatch.setattr(scene3d, "library", lambda: OFFERED)
    return sent


def _turn(**more):
    return scene3d.answer("Put it there", ["2"], scene3d.read_scene(scene()),
                          [{"who": "hand", "text": "Cabinet, moved"}], OWN, level="adult", **more)


def test_the_model_is_the_one_for_program_code_and_is_handed_the_scene(monkeypatch):
    sent = _model(monkeypatch, '```json\n{"change": null, "reply": "Where?"}\n```')
    assert _turn() == {"change": None, "reply": "Where?", "model_used": "test"}
    assert sent[0]["role"] == "CODING_MODEL"
    asked = sent[0]["messages"][1]["content"]
    for part in ("Drawer 3", "wooden_ladder", "Changed by hand: Cabinet, moved", 'Selected: ["2"]', "Put it there"):
        assert part in asked
    assert not {"max_tokens", "model_override"} & set(sent[0])


def test_what_the_person_put_into_the_library_can_be_brought_in(monkeypatch):
    sent = _model(monkeypatch, '{"change": {"do": "add", "what": "own1", "x": 1, "z": 0}, "reply": ""}')
    assert _turn()["change"] == {"do": "add", "what": "own1", "x": 1.0, "z": 0.0}
    assert '{"id": "own1", "kind": "picture", "what": "a fox of light"}' in sent[0]["messages"][1]["content"]


def test_what_was_kept_out_of_a_scene_is_told_apart():
    own = scene3d.read_own_things([
        {"id": "own1", "kind": "3d", "name": "Chair", "kept": True},
        {"id": "own2", "kind": "3d", "name": "Fox", "kept": False}])
    assert own == [{"id": "own1", "kind": "object", "what": "Chair", "kept": True},
                   {"id": "own2", "kind": "object", "what": "Fox"}]


def test_the_library_is_handed_over_folder_by_folder_and_first(monkeypatch):
    sent = _model(monkeypatch, '{"change": null, "reply": "Where?"}')
    _turn()
    assert sent[0]["messages"][1]["content"].startswith("""The library:
[tools/garden]
wooden_ladder | wooden stepladder | 0.96 x 0.5 x 1.34
[tools/hand]
wooden_axe | axe | 0.2 x 0.05 x 0.7
pliers | pliers | 0.06 x 0.02 x 0.2

""")


def test_the_model_is_told_what_is_a_sheet():
    flat = scene()
    flat["things"][1]["flat"] = "video"
    read = scene3d.read_scene(flat)["things"]
    assert read[1]["sheet"] == "video" and "sheet" not in read[0]


def test_an_unreadable_answer_is_asked_for_once_more(monkeypatch):
    sent = _model(monkeypatch, '{"change": {"do": "move", "id": "77", "by": [0,0,1]}, "reply": ""}',
                  '{"change": {"do": "remove", "id": "2"}, "reply": ""}')
    assert _turn()["change"] == {"do": "remove", "id": "2"}
    assert '"id" has to be the id' in sent[1]["messages"][-1]["content"]


def test_a_change_outside_its_place_is_not_taken_for_none(monkeypatch):
    _model(monkeypatch, '{"do": "move", "id": "1", "by": [1, 0, 0], "reply": "Moved."}',
           '{"change": {"do": "move", "id": "1", "by": [1, 0, 0]}, "reply": ""}')
    assert _turn()["change"] == {"do": "move", "id": "1", "by": [1.0, 0.0, 0.0]}


def test_half_a_character_is_left_out_of_a_text():
    broken = scene()
    broken["things"][1]["name"] = "猫\ud83d"
    assert scene3d.read_scene(broken)["things"][1]["name"] == "猫"


def test_a_second_unreadable_answer_is_an_error(monkeypatch):
    _model(monkeypatch, "I moved it.", '{"change": null, "reply": ""}')
    with pytest.raises(scene3d.UnreadableAnswer):
        _turn()


@pytest.fixture()
def client(monkeypatch, tmp_path):
    app = Flask(__name__)
    app.register_blueprint(scene3d_routes.scene3d_bp)
    monkeypatch.setattr("my_app.services.safety_level_resolver.resolve_safety_level", lambda: "kids")
    monkeypatch.setattr(scene3d.config, "SCENE3D_LIBRARY_DIR", tmp_path)
    return app.test_client()


def _checks(monkeypatch, refuse=()):
    """The gate, answering without a model; every text it was asked about."""
    asked = []

    def verdict(text, field):
        passed = text not in refuse
        return Verdict(passed, "intake", "kids", field, "" if passed else "content", "")

    def intake(text, *, level, kind, field):
        assert (level, kind) == ("kids", "chat")
        asked.append((field, text))
        return verdict(text, field)

    def result(text, *, level, field):
        asked.append((field, text))
        return verdict(text, field)

    monkeypatch.setattr(scene3d_routes, "check_intake", intake)
    monkeypatch.setattr(scene3d_routes, "check_result_text", result)
    return asked


def _body(**more):
    return {"message": "Put it there", "scene": scene(), "selected": ["1.4"],
            "history": [{"who": "user", "text": "A"}, {"who": "assistant", "text": "B"}]} | more


def test_a_turn_checks_the_message_the_names_the_history_and_the_reply(client, monkeypatch):
    asked = _checks(monkeypatch, refuse=("A",))
    sent = _model(monkeypatch, '{"change": null, "reply": "Where?"}')
    answer = client.post("/api/flow/scene3d/turn", json=_body())
    assert answer.status_code == 200 and answer.get_json()["reply"] == "Where?"
    assert asked == [("message", "Put it there"), ("scene", "Cabinet"), ("scene", "Drawer 3"),
                     ("scene", "Watering can"), ("history", "A"), ("history", "B"), ("reply", "Where?")]
    transcript = sent[0]["messages"][1]["content"]
    assert "You: B" in transcript and "The person: A" not in transcript


def test_a_refused_name_in_the_library_is_left_out(client, monkeypatch):
    asked = _checks(monkeypatch, refuse=("Somebody",))
    sent = _model(monkeypatch, '{"change": null, "reply": "Where?"}')
    answer = client.post("/api/flow/scene3d/turn", json=_body(library=[
        {"id": "own1", "kind": "3d", "name": "Somebody"}, {"id": "own2", "kind": "image", "name": "A fox"}]))
    assert answer.status_code == 200
    assert ("library", "Somebody") in asked and ("library", "A fox") in asked
    transcript = sent[0]["messages"][1]["content"]
    assert "A fox" in transcript and "Somebody" not in transcript


def test_the_names_the_model_gives_are_checked_like_its_reply(client, monkeypatch):
    asked = _checks(monkeypatch)
    built = json.dumps({"do": "build", "name": "Table", "parts": [BOARD, BOARD]})
    _model(monkeypatch, '{"change": %s, "reply": "The lamp is still to come."}' % built)
    answer = client.post("/api/flow/scene3d/turn", json=_body()).get_json()
    assert answer["change"]["name"] == "Table"
    assert asked[-3:] == [("reply", "The lamp is still to come."), ("reply", "Table"), ("reply", "Board")]


@pytest.mark.parametrize("refused", ["Put it there", "Cabinet", "Where?"])
def test_a_refused_text_ends_the_turn_with_the_block_message(client, monkeypatch, refused):
    _checks(monkeypatch, refuse=(refused,))
    _model(monkeypatch, '{"change": null, "reply": "Where?"}')
    answer = client.post("/api/flow/scene3d/turn", json=_body())
    assert answer.status_code == 403 and answer.get_json()["safety_block"]["reason_key"] == "content"


@pytest.mark.parametrize("wrong", [
    {"message": " "}, {"message": 5}, {"scene": None}, {"selected": ["9"]}, {"selected": "1.4"}, {"selected": [["1.4"]]},
    {"history": [{"who": "x"}]}, {"history": [{"who": ["user"], "text": "A"}]},
    {"library": "own1"}, {"library": [{"id": "Some Street 5", "kind": "3d", "name": "A"}]},
    {"library": [{"id": "own1", "kind": ["3d"], "name": "A"}]}, {"library": [{"id": "own1", "kind": "3d"}]}])
def test_a_body_that_describes_no_turn_is_refused_before_any_check(client, monkeypatch, wrong):
    asked = _checks(monkeypatch)
    assert client.post("/api/flow/scene3d/turn", json=_body(**wrong)).status_code == 400
    assert asked == []


@pytest.mark.parametrize("ends", ["with an answer", "with an error"])
def test_a_turn_whose_reader_left_is_stopped_and_checks_no_reply(monkeypatch, ends):
    """Whether the model answered for nobody or its prompt was interrupted."""
    asked = _checks(monkeypatch)
    left = threading.Event()

    def call(messages, **kwargs):
        left.set()
        for _ in range(200):
            if generation_abort.CURRENT_RUN_ID.get() in generation_abort._aborted:
                break
            time.sleep(0.01)
        if ends == "with an error":
            raise RuntimeError("interrupted")
        return {"content": '{"change": null, "reply": "Where?"}', "model_used": "test"}

    monkeypatch.setattr("my_app.routes.chat_routes.call_chat_helper", call)
    monkeypatch.setattr(scene3d, "library", lambda: OFFERED)
    answer, status = scene3d_routes._run_turn(_body(), "kids", client_gone=left)
    assert (answer["status"], status) == ("cancelled", generation_abort.STOPPED_STATUS)
    assert ("reply", "Where?") not in asked


def test_every_object_has_what_the_window_and_the_download_need():
    raw = json.loads(scene3d.CATALOGUE.read_text(encoding="utf-8"))
    things = raw["things"]
    assert len(things) == len({t["id"] for t in things}) == len(scene3d._catalogue())
    for thing in scene3d._catalogue().values():
        if thing["ground"]:
            assert thing["folder"] == "ground" and thing["what"] and thing["ground"]["colour"].startswith("#")
            assert (scene3d.CATALOGUE.parent / "scene3d_thumbs" / f"{thing['id']}.webp").is_file(), thing["id"]
            assert (thing["source"] == "") == (thing["license"] == "") == (thing.get("asset") is None), thing["id"]
            continue
        assert thing["license"] in ("CC0", "CC BY 4.0", "MIT") and thing["authors"], thing["id"]
        # CC BY asks for the title and the address beside the name.
        assert thing["license"] != "CC BY 4.0" or thing["title"], thing["id"]
        assert thing["page"].startswith("https://") and not set("{}") & set(thing["page"]), thing["id"]
        assert not thing["page"].endswith("None"), thing["id"]
        assert 1 <= len(thing["folder"].split("/")) <= 2 and thing["what"], thing["id"]
        assert len(thing["size"]) == 3 and all(side > 0 for side in thing["size"]), thing["id"]
        if isinstance(thing.get("from"), str):
            assert len(thing["sha256"]) == 64, thing["id"]
    # A folder stands in one place of the list: the window opens it once.
    order = [t["folder"] for t in things]
    for way in (order, [folder.split("/")[0] for folder in order]):
        assert sum(a != b for a, b in zip(way, way[1:])) + 1 == len(set(way))


def test_the_library_offers_what_is_installed_and_hands_out_nothing_else(client, tmp_path):
    folder = tmp_path / "wooden_ladder"
    folder.mkdir()
    (folder / "wooden_ladder_1k.gltf").write_text("{}")
    (tmp_path / "adjustable_wrench").mkdir()
    (tmp_path / "adjustable_wrench" / "adjustable_wrench_1k.gltf").write_text("{}")
    (tmp_path / "secret").write_text("x")
    things = client.get("/api/flow/scene3d/library").get_json()["things"]
    assert [t["id"] for t in things] == ["adjustable_wrench", "wooden_ladder"]
    assert all(client.get(t["url"]).status_code == 200 for t in things)
    assert things[0]["source"] == "Poly Haven" and things[1]["parts"][0] == ["wooden_ladder_supports", "frame"]
    assert (things[0]["page"], things[0]["reduced"]) == ("https://polyhaven.com/a/adjustable_wrench", False)
    for path in ("wooden_ladder/../secret", "nothing/secret", "wooden_ladder/%2e%2e/secret"):
        assert client.get(f"/api/flow/scene3d/library/{path}").status_code == 404


def test_every_source_says_where_it_is_and_under_which_licence():
    for source in json.loads(scene3d.CATALOGUE.read_text(encoding="utf-8"))["sources"].values():
        assert source["license"] and source["page"].startswith("https://") or not any(source.values())


# ── What the window leaves (POST /keep, 2026-12-18) ──────────────────────────

GLB = b"glTF\x02\x00\x00\x00" + bytes(12)
JPEG = b"\xff\xd8\xff\xe0" + bytes(16)
DEVICE = "0b6f2c1e-6a43-4c1b-9d1e-2f3a4b5c6d7e_2026-12-18"


@pytest.fixture()
def keeping(monkeypatch, tmp_path):
    """The window's keep and the favourites, on a storage of their own, with a
    picture check that answers without a model and writes its verdict as the
    real one does."""
    import config
    from my_app.routes import favorites_routes

    monkeypatch.setattr(config, "JSON_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(favorites_routes, "JSON_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(favorites_routes, "resolve_safety_level", lambda: "kids")
    monkeypatch.setattr(favorites_routes, "_restorable", lambda recorder, at: True)
    monkeypatch.setattr("my_app.services.safety_level_resolver.resolve_safety_level", lambda: "kids")
    (tmp_path / "favorites.json").write_text(
        json.dumps({"version": "1.0", "mode": "global", "favorites": []}), encoding="utf-8")
    state = {"refuse": False, "pictures": []}

    def picture(path, *, level, recorder, entity):
        state["pictures"].append((path.read_bytes()[:3], entity))
        verdict = Verdict(not state["refuse"], "result", level, "image",
                          "content" if state["refuse"] else "", "")
        recorder.mark_entity_safety(entity, verdict.passed, reason=verdict.reason, level=level)
        return verdict

    monkeypatch.setattr(scene3d_routes, "check_result_image", picture)
    app = Flask(__name__)
    app.register_blueprint(scene3d_routes.scene3d_bp)
    app.register_blueprint(favorites_routes.favorites_bp)
    return app.test_client(), tmp_path, state


def _leave(client, mesh=GLB, still=JPEG, names="Desk, Dog", device_id=DEVICE):
    import io
    form = {"names": names, "device_id": device_id}
    if mesh is not None:
        form["mesh"] = (io.BytesIO(mesh), "scene.glb")
    if still is not None:
        form["still"] = (io.BytesIO(still), "scene.jpg")
    return client.post("/api/flow/scene3d/keep", data=form, content_type="multipart/form-data")


def _entities(storage, run_id):
    folder, = storage.glob(f"*/{DEVICE}/{run_id}")
    return json.loads((folder / "metadata.json").read_text(encoding="utf-8"))["entities"]


def test_a_scene_is_kept_as_a_3d_result_is(keeping, monkeypatch):
    client, storage, state = keeping
    asked = _checks(monkeypatch)
    answer = _leave(client)
    assert answer.status_code == 201, answer.get_json()
    run_id = answer.get_json()["run_id"]
    assert answer.get_json() == {"run_id": run_id, "mesh": f"/api/media/3d/{run_id}",
                                 "still": f"/api/media/image/{run_id}/0"}
    entities = _entities(storage, run_id)
    assert [e["type"] for e in entities] == ["input", "output_image", "output_3d"]
    assert asked == [("names", "Desk, Dog")]
    assert state["pictures"] == [(b"\xff\xd8\xff", entities[1]["sequence"])]
    from my_app.services.pipeline_recorder import SAFETY_VERDICT_KEY
    assert entities[1]["metadata"][SAFETY_VERDICT_KEY]["safe"] is True
    # Starred, it is a 3D favourite like any other, under the names of the scene.
    starred = client.post("/api/favorites", json={"run_id": run_id, "media_type": "3d", "device_id": DEVICE})
    assert starred.status_code == 201, starred.get_json()
    assert starred.get_json()["favorite"]["thumbnail_url"] == f"/api/media/3d/{run_id}"
    listed, = client.get(f"/api/favorites?device_id={DEVICE}&view_mode=per_user").get_json()["favorites"]
    assert (listed["run_id"], listed["input_preview"], listed["exists"]) == (run_id, "Desk, Dog", True)


def test_a_refused_picture_leaves_no_model(keeping, monkeypatch):
    client, storage, state = keeping
    _checks(monkeypatch)
    state["refuse"] = True
    answer = _leave(client)
    assert answer.status_code == 403 and answer.get_json()["error"] == "safety_blocked"
    metadata, = storage.rglob("metadata.json")
    assert "output_3d" not in [e["type"] for e in json.loads(metadata.read_text())["entities"]]


def test_refused_names_leave_no_run(keeping, monkeypatch):
    client, storage, state = keeping
    _checks(monkeypatch, refuse=("Desk, Dog",))
    assert _leave(client).status_code == 403
    assert not list(storage.rglob("metadata.json")) and state["pictures"] == []


@pytest.mark.parametrize("what", [
    {"mesh": None}, {"still": None}, {"mesh": b"{\"asset\": {}}"}, {"still": b"\x89PNG\r\n"},
    {"device_id": "../../elsewhere"},
])
def test_refuses_what_is_no_scene(keeping, monkeypatch, what):
    client, storage, _ = keeping
    _checks(monkeypatch)
    assert _leave(client, **what).status_code == 400
    assert not list(storage.rglob("metadata.json"))


# ── Blender (POST /render, /blend, 2026-12-19) ───────────────────────────────

def _glb(**said):
    import struct
    text = json.dumps({"asset": {"version": "2.0"}, **said}).encode()
    text += b" " * (-len(text) % 4)
    return struct.pack("<4sIII4s", b"glTF", 2, 20 + len(text), len(text), b"JSON") + text


SCENE = _glb(nodes=[{"extras": {"scene3d": {"title": "Cow", "origin": "Cow by A, CC BY 4.0"}}},
                    {"extras": {"scene3d": {"title": "Mine"}}}, {"extras": 3}, {}])
VIEW = {"eye": {"matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 5, 1], "fov": 34, "shift": -0.2},
        "light": {"direction": 38, "height": 46}, "ground": "plain_floor", "exposure": 0.06, "size": [800, 600]}


def _send(client, path, mesh=SCENE, view=VIEW, still=JPEG):
    import io
    form = {"names": "Cow", "device_id": DEVICE, "mesh": (io.BytesIO(mesh), "scene.glb"),
            "still": (io.BytesIO(still), "scene.jpg"),
            "view": view if isinstance(view, str) else json.dumps(view)}
    return client.post(f"/api/flow/scene3d/{path}", data=form, content_type="multipart/form-data")


@pytest.fixture()
def blender(keeping, monkeypatch):
    """The two ways through Blender, without it: what it was asked, and what it
    answers."""
    from my_app.services import scene3d_blender
    client, storage, state = keeping
    _checks(monkeypatch)
    given = state["blender"] = []

    def made(answer):
        def run(model, view, *_):
            given.append((model, view))
            if state.get("fails"):
                raise RuntimeError("Blender: no memory")
            return answer
        return run

    checked = scene3d_routes.check_result_image
    monkeypatch.setattr(scene3d_routes, "check_result_image", lambda what, **kw: checked(what, **kw)
                        if "recorder" in kw else Verdict(not state["refuse"], "result", kw["level"], "image", "", ""))
    monkeypatch.setattr(scene3d_blender, "picture", made(JPEG))
    monkeypatch.setattr(scene3d_blender, "file", made(b"BLENDER"))
    return client, storage, state


def test_a_rendered_scene_is_a_run_with_a_picture_and_who_made_what_is_in_it(blender):
    client, storage, state = blender
    answer = _send(client, "render")
    assert answer.status_code == 200, answer.get_json()
    run_id = answer.get_json()["run_id"]
    assert answer.get_json() == {"run_id": run_id, "image": f"/api/media/image/{run_id}/0"}
    entities = _entities(storage, run_id)
    assert [e["type"] for e in entities] == ["input", "output_image"]
    assert entities[1]["metadata"]["origins"] == ["Cow: Cow by A, CC BY 4.0"]
    (model, view), = state["blender"]
    assert model == SCENE and view == {**VIEW, "clouds": None, "path": None, "ground": None, "size": [1920, 1440]}


CLOUDS = {"share": 0.5, "overhead": [7.6, 7.0, 6.4], "spot": [2602.2, 2130.3, 1642.3], "wide": 5.5}


def test_blender_is_handed_the_clouds_of_the_window(blender):
    client, _, state = blender
    assert _send(client, "render", view={**VIEW, "clouds": CLOUDS}).status_code == 200
    assert state["blender"][0][1]["clouds"] == CLOUDS
    for wrong in ({}, 3, {**CLOUDS, "share": 0}, {**CLOUDS, "spot": [1, 2]}, {**CLOUDS, "overhead": [1, "a", 2]},
                  {**CLOUDS, "overhead": [1, -1, 2]}, {**CLOUDS, "wide": 90}):
        assert _send(client, "render", view={**VIEW, "clouds": wrong}).status_code == 400
    assert len(state["blender"]) == 1


PATH = {"rate": 30, "frames": [{"matrix": VIEW["eye"]["matrix"], "lens": 40}, {"matrix": VIEW["eye"]["matrix"], "lens": 85}]}


def test_blender_is_handed_the_focal_length_and_the_travel_of_the_camera(blender):
    client, _, state = blender
    assert _send(client, "blend", view={**VIEW, "eye": {**VIEW["eye"], "lens": 35}, "path": PATH}).status_code == 200
    handed = state["blender"][0][1]
    assert handed["eye"]["lens"] == 35 and handed["path"] == PATH
    frame = PATH["frames"][0]
    for wrong in ({**PATH, "rate": 0}, {**PATH, "rate": 1.5}, {**PATH, "rate": True}, {**PATH, "frames": [frame]},
                  {**PATH, "frames": [{**frame, "matrix": [1] * 15}] * 2}, {**PATH, "frames": [{**frame, "lens": 0}] * 2},
                  {**PATH, "frames": [{**frame, "matrix": [1] * 15 + ["a"]}] * 2}, {"rate": 30}, "x"):
        assert _send(client, "blend", view={**VIEW, "path": wrong}).status_code == 400
    assert _send(client, "blend", view={**VIEW, "eye": {**VIEW["eye"], "lens": 5000}}).status_code == 400
    assert len(state["blender"]) == 1


MP4 = b"\x00\x00\x00\x18ftypisom" + bytes(64)


def test_a_video_of_the_scene_is_a_run_as_a_generated_video_is(blender, monkeypatch):
    import io
    client, storage, state = blender
    asked = []

    def video(path, *, level, recorder, entity):
        asked.append(open(path, "rb").read(12))
        return Verdict(not state["refuse"], "result", level, "video", "", "")

    monkeypatch.setattr(scene3d_routes, "check_result_video", video)

    def send(content, names="Cow"):
        form = {"names": names, "device_id": DEVICE, "film": (io.BytesIO(content), "scene.mp4")}
        return client.post("/api/flow/scene3d/film", data=form, content_type="multipart/form-data")

    answer = send(MP4)
    assert answer.status_code == 200, answer.get_json()
    run_id = answer.get_json()["run_id"]
    assert answer.get_json() == {"run_id": run_id, "video": f"/api/media/video/{run_id}/0"}
    entities = _entities(storage, run_id)
    assert [e["type"] for e in entities] == ["input", "output_video"]
    assert entities[1]["metadata"]["format"] == "mp4" and asked == [MP4[:12]]
    webm = send(b"\x1a\x45\xdf\xa3" + bytes(32))
    assert webm.status_code == 200 and _entities(storage, webm.get_json()["run_id"])[1]["metadata"]["format"] == "webm"
    assert send(b"no video at all").status_code == 400
    state["refuse"] = True
    assert send(MP4).status_code == 403 and len(asked) == 3


def _film(content=MP4):
    return {"film": content, "kind": "mp4", "names": "Cow", "device_id": DEVICE, "made_of": {}}


def _rendering():
    return {"model": SCENE, "origins": [], "view": VIEW, "names": "Cow", "device_id": DEVICE, "made_of": {}}


@pytest.mark.parametrize("work, asked, check", [
    ("_run_film", _film, "check_result_video"), ("_run_render", _rendering, "check_result_image"),
])
def test_a_stop_during_the_check_keeps_nothing(blender, monkeypatch, work, asked, check):
    """The reader leaves while the check looks (UCD-966, finding 2). An
    interrupted check gives no verdict, which counts as refused: that is no
    refusal to say to anybody, and the file it looked at goes."""
    import threading
    import time
    from my_app.services import generation_abort
    _, storage, _ = blender
    gone = threading.Event()

    def interrupted(path, *, level, recorder, entity):
        assert path.is_file()
        gone.set()
        until = time.time() + 5
        while not generation_abort.current_run_aborted() and time.time() < until:
            time.sleep(0.01)
        return Verdict(False, "result", level, "video", "no verdict", "")

    monkeypatch.setattr(scene3d_routes, check, interrupted)
    payload, status = getattr(scene3d_routes, work)(asked(), "kids", client_gone=gone)
    assert (payload["status"], status) == ("cancelled", 499)
    assert not [p for p in storage.rglob("*") if p.is_file() and DEVICE in str(p)]


def test_a_render_stopped_in_the_queue_starts_no_blender(monkeypatch):
    import contextlib
    import threading
    from my_app.services import gpu_lease_client, scene3d_blender
    gone, started = threading.Event(), []

    @contextlib.contextmanager
    def lease(**_):
        gone.set()  # the reader left while the run stood in the queue
        yield

    monkeypatch.setattr(gpu_lease_client, "gpu_lease_sync", lease)
    monkeypatch.setattr(scene3d_blender, "_run", lambda *a: started.append(a))
    with pytest.raises(scene3d_blender.Stopped):
        scene3d_blender.picture(SCENE, VIEW, gone)
    assert started == []


def test_a_scene_with_somebodys_own_picture_in_it_is_marked_as_edited(blender, monkeypatch):
    """The window says it (`own_picture`), since it alone knows what stands in
    the scene; without the word it is generated, as before."""
    import io
    from my_app.services import scene3d_blender, watermark_service as ws
    from PIL import Image
    client, storage, _ = blender
    out = io.BytesIO()
    Image.new("RGB", (64, 64), "gray").save(out, format="JPEG")
    still = out.getvalue()
    monkeypatch.setattr(scene3d_blender, "picture", lambda *_: still)

    def values(path, **more):
        form = {"names": "Cow", "device_id": DEVICE, "mesh": (io.BytesIO(SCENE), "scene.glb"),
                "still": (io.BytesIO(still), "scene.jpg"), "view": json.dumps(VIEW), **more}
        answer = client.post(f"/api/flow/scene3d/{path}", data=form, content_type="multipart/form-data")
        assert answer.status_code in (200, 201), answer.get_json()
        folder, = storage.glob(f"*/{DEVICE}/{answer.get_json()['run_id']}/final")
        return {ws.disclosed_source_type(file.read_bytes()) for file in folder.iterdir()
                if file.suffix in (".jpg", ".glb")}

    for path in ("keep", "render"):
        assert values(path) == {ws.DIGITAL_SOURCE_TYPE_AI}
        assert values(path, own_picture="true") == {ws.DIGITAL_SOURCE_TYPE_MODIFIED}


def test_clouds_come_and_stay_until_somebody_speaks_of_them():
    sun = {"do": "light", "direction": 10, "height": 20}
    assert change({**sun, "cloud": 70}) == {**sun, "cloud": 70} and change(sun) == {**sun, "cloud": 0}
    covered = scene()
    covered["light"]["cloud"] = 55
    assert scene3d.read_change(sun, scene3d.read_scene(covered), OFFERED) == {**sun, "cloud": 55}
    with pytest.raises(scene3d.UnreadableAnswer):
        change({**sun, "cloud": 101})


def test_blender_lays_the_ground_of_the_window_and_the_picture_says_whose_it_is(blender, monkeypatch, tmp_path):
    client, storage, state = blender
    monkeypatch.setattr("config.SCENE3D_LIBRARY_DIR", str(tmp_path))
    assert _send(client, "render", view={**VIEW, "ground": "ground_sand"}).status_code == 400
    (tmp_path / "ground_sand").mkdir()
    for name in ("color", "normal", "rough"):
        (tmp_path / "ground_sand" / f"{name}.jpg").write_bytes(JPEG)
    run_id = _send(client, "render", view={**VIEW, "ground": "ground_sand"}).get_json()["run_id"]
    (_, view), = state["blender"]
    assert view["ground"]["color"] == str(tmp_path / "ground_sand" / "color.jpg") and view["ground"]["loose"] is True
    assert _entities(storage, run_id)[1]["metadata"]["origins"][-1] == "trodden sand: Poly Haven · Rob Tuytel · CC0"


def test_a_scene_goes_out_as_a_blender_file_and_leaves_no_run(blender):
    client, storage, state = blender
    answer = _send(client, "blend")
    assert answer.status_code == 200 and answer.data == b"BLENDER"
    assert "scene_ai_generated.blend" in answer.headers["Content-Disposition"]
    assert not list(storage.rglob("metadata.json"))
    state["refuse"] = True
    assert _send(client, "blend").status_code == 403 and len(state["blender"]) == 1


@pytest.mark.parametrize("path", ["render", "blend"])
def test_what_stopped_blender_is_said(blender, path):
    client, storage, state = blender
    state["fails"] = True
    answer = _send(client, path)
    assert (answer.status_code, answer.get_json()) == (502, {"error": "Blender: no memory"})
    assert not list(storage.rglob("metadata.json"))


@pytest.mark.parametrize("path", ["render", "blend"])
@pytest.mark.parametrize("what", [
    {"mesh": GLB}, {"mesh": b"{}"},
    # Blender would open what such a model names on this machine.
    {"mesh": _glb(images=[{"uri": "../../secret.png"}])}, {"mesh": _glb(buffers=[{"uri": "a.bin"}])},
    {"view": "{"}, {"view": {}}, {"view": {**VIEW, "size": [0, 600]}}, {"view": {**VIEW, "size": [800, 600, 1]}},
    {"view": {**VIEW, "light": {"direction": 0, "height": 91}}}, {"view": {**VIEW, "light": {"direction": "a", "height": 1}}},
    {"view": {**VIEW, "eye": {**VIEW["eye"], "matrix": [1, 2]}}},
    {"view": {**VIEW, "ground": "wooden_ladder"}}, {"view": {**VIEW, "ground": ["plain_floor"]}}, {"view": {**VIEW, "exposure": 0}},
])
def test_blender_is_not_asked_about_what_is_no_scene(blender, path, what):
    client, _, state = blender
    assert _send(client, path, **what).status_code == 400 and not state["blender"]


def test_blender_ends_with_the_reader_and_says_why_it_failed(monkeypatch, tmp_path):
    """Over a program that stands in for Blender."""
    from types import SimpleNamespace

    from my_app.services import scene3d_blender
    program = tmp_path / "blender"
    service = SimpleNamespace(blender_path=str(program), scripts_path=tmp_path)
    monkeypatch.setattr(scene3d_blender, "get_blender_service", lambda: service)

    def stands_in(script):
        program.write_text("#!/bin/sh\n" + script, encoding="utf-8")
        program.chmod(0o755)

    stands_in("echo 'KeyError: no sky'; echo; echo 'Blender quit'; exit 1")
    with pytest.raises(RuntimeError, match="KeyError: no sky"):
        scene3d_blender.file(SCENE, VIEW)
    stands_in("exec sleep 30")
    left, began = threading.Event(), time.monotonic()
    threading.Timer(0.3, left.set).start()
    with pytest.raises(scene3d_blender.Stopped):
        scene3d_blender._run(SCENE, VIEW, "picture", "scene.jpg", left)
    assert time.monotonic() - began < 10
