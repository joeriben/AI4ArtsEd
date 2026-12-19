"""The list a scene of the 3D window is made from (services/scene3d_list.py): what
an answer may carry, and what its two routes check."""
import json

import pytest
from flask import Flask

from my_app.routes import scene3d_routes
from my_app.services import scene3d, scene3d_list
from my_app.services.safety_gate import Verdict

SHELF = [{"id": "ground_grass", "folder": "ground", "what": "grass", "ground": {"tile": 1}},
         {"id": "desk", "folder": "furniture/tables", "what": "desk", "size": [1.6, 0.8, 0.75]}]
GRASS = {"name": "Grass", "what": "", "size": [30, 0.01, 30], "count": 1, "library": "ground_grass"}
DESK = {"name": "Desk", "what": "Grey steel.", "size": [1.6, 0.75, 0.8], "count": 1, "library": "desk"}
CHAIR = {"name": "Chair", "what": "Wood.", "size": [0.4, 0.9, 0.4], "count": 4, "library": None}
LAMP = {"name": "Lamp", "what": "", "size": [0.2, 0.5, 0.2], "count": 1, "library": None}
BOARD = {"name": "Board", "look": {"color": "#884422"}, "solids": [{"solid": "box", "size": [1, 0.1, 1]}]}


def read(*objects):
    return scene3d_list.read_list({"objects": list(objects)}, SHELF)


def test_a_list_keeps_what_the_window_puts_together():
    assert read(DESK | {"on": None, "colour": "x"}, CHAIR | {"beside": 1, "side": "around", "facing": 1},
                LAMP | {"on": 1, "beside": 1, "count": None}) == [
        DESK, CHAIR | {"beside": 1, "side": "around", "facing": 1}, LAMP | {"on": 1}]


def test_the_ground_is_one_and_nothing_stands_on_it_but_on_the_floor():
    assert read(GRASS | {"count": 3}, DESK | {"on": 1}, LAMP | {"on": 2}, GRASS | {"beside": 2}) == [
        GRASS, DESK, LAMP | {"on": 2}, GRASS | {"library": None, "beside": 2, "side": "right"}]


def test_a_find_that_is_not_in_the_library_is_none():
    assert read(DESK | {"library": "throne"})[0]["library"] is None


@pytest.mark.parametrize("objects, word", [
    ([DESK | {"name": " "}], "name"), ([DESK | {"size": [1, 2]}], "size"),
    ([DESK | {"size": [0, 0, 0]}], "size"), ([DESK | {"size": [1, 1, 900]}], "size"),
    ([DESK | {"count": 0}], "count"), ([DESK | {"count": 1.5}], "count"),
    ([DESK | {"on": 1}], "earlier"), ([DESK, LAMP | {"on": 3}], "earlier"), ([DESK, LAMP | {"on": "Desk"}], "earlier"),
    ([DESK, CHAIR | {"beside": 1, "side": "above"}], "side"), (["Desk"], "object 1")])
def test_a_list_that_is_none_says_what_is_wrong_with_it(objects, word):
    with pytest.raises(scene3d.UnreadableAnswer, match=word):
        read(*objects)


@pytest.fixture()
def asked(monkeypatch):
    """The routes with a model that answers what `left` holds, and a gate that
    refuses what `refuse` holds."""
    class Asked:
        left, sent, checked, refuse = [], [], [], set()
    seen = Asked()
    seen.left, seen.sent, seen.checked, seen.refuse = [], [], [], set()

    def call(messages, **kwargs):
        seen.sent.append({"messages": [dict(m) for m in messages], **kwargs})
        return {"content": seen.left.pop(0), "thinking": None, "model_used": "test"}

    def gate(text, *, level, field, kind="result"):
        seen.checked.append((kind, text))
        return Verdict(text not in seen.refuse, "intake", level, field, "content" if text in seen.refuse else "", "")

    app = Flask(__name__)
    app.register_blueprint(scene3d_routes.scene3d_bp)
    monkeypatch.setattr("my_app.services.safety_level_resolver.resolve_safety_level", lambda: "kids")
    monkeypatch.setattr("my_app.routes.chat_routes.call_chat_helper", call)
    monkeypatch.setattr(scene3d, "library", lambda: SHELF)
    monkeypatch.setattr(scene3d_routes, "check_intake", gate)
    monkeypatch.setattr(scene3d_routes, "check_result_text", gate)
    seen.post = lambda path, body: app.test_client().post(f"/api/flow/scene3d/{path}", json=body)
    return seen


def test_a_description_becomes_a_list(asked):
    asked.left = [json.dumps({"objects": [DESK, LAMP | {"on": 1}]})]
    answer = asked.post("split", {"text": "A study.", "there": ["Fox"]})
    assert answer.status_code == 200
    assert answer.get_json() == {"objects": [DESK, LAMP | {"on": 1}], "model_used": "test"}
    assert asked.checked == [("chat", "A study."), ("chat", "Fox"), ("result", "Desk: Grey steel.\nLamp")]
    assert asked.sent[0]["role"] == "CODING_MODEL" and "max_tokens" not in asked.sent[0]
    request = asked.sent[0]["messages"][1]["content"]
    assert "desk | desk | 1.6 x 0.8 x 0.75" in request and "Fox" in request and request.endswith("A study.")


def test_a_list_that_cannot_be_read_is_asked_for_once_more(asked):
    asked.left = ['{"objects": [{"name": ""}]}', json.dumps({"objects": [LAMP]})]
    assert asked.post("split", {"text": "A lamp."}).get_json()["objects"] == [LAMP]
    assert "name" in asked.sent[1]["messages"][-1]["content"]
    asked.left = ["no", "no"]
    assert asked.post("split", {"text": "A lamp."}).status_code == 502


def test_a_description_that_names_nothing_new_leaves_the_list_empty(asked):
    asked.left = ['{"objects": []}']
    assert asked.post("split", {"text": "A lamp.", "there": ["Lamp"]}).get_json()["objects"] == []
    assert len(asked.sent) == 1


def test_one_object_is_built_and_its_parts_are_checked(asked):
    asked.left = [json.dumps({"parts": [BOARD, BOARD]})]
    answer = asked.post("make", {"name": "Table", "what": "Oak.", "size": [1, 0.7, 1], "text": "A study.", "others": ["Lamp"]})
    assert answer.status_code == 200 and answer.get_json()["parts"] == [BOARD, BOARD]
    assert asked.checked == [("chat", "Table"), ("chat", "Oak."), ("chat", "A study."), ("chat", "Lamp"), ("result", "Board")]
    request = asked.sent[0]["messages"][1]["content"]
    assert request.endswith("Build this one object:\nTable\nOak.\nAbout 1 wide, 0.7 high and 1 deep.")


@pytest.mark.parametrize("path, body, refused", [
    ("split", {"text": "A study."}, "A study."), ("split", {"text": "A study."}, "Lamp"),
    ("make", {"name": "Table", "size": [1, 1, 1]}, "Table"), ("make", {"name": "Table", "size": [1, 1, 1]}, "Board")])
def test_a_refused_text_ends_it_with_the_block_message(asked, path, body, refused):
    asked.refuse = {refused}
    asked.left = [json.dumps({"objects": [LAMP]} if path == "split" else {"parts": [BOARD]})]
    answer = asked.post(path, body)
    assert answer.status_code == 403 and answer.get_json()["safety_block"]["reason_key"] == "content"


@pytest.mark.parametrize("path, body", [
    ("split", {}), ("split", {"text": " "}), ("split", {"text": "A", "there": "B"}), ("split", {"text": "A", "there": [1]}),
    ("make", {"size": [1, 1, 1]}), ("make", {"name": "A"}), ("make", {"name": "A", "size": [1, 0, 1]}),
    ("make", {"name": "A", "size": [1, 1, 1], "others": "B"})])
def test_a_body_that_describes_nothing_is_refused_before_any_check(asked, path, body):
    assert asked.post(path, body).status_code == 400
    assert asked.checked == [] and asked.sent == []
