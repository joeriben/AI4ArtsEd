"""The visible sign and the spoken announcement (2026-12-23).

What leaves the platform carries them where the page asked with
`?sign=<language>&form=chip|band`; the stored file never does (services/ai_sign, ARCHITECTURE
PART 36, section 12). The voice is a stand-in here: the tests hold what is done
with what it says.
"""
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from my_app.services import ai_sign  # noqa: E402
from my_app.services import watermark_service as ws  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="no ffmpeg")

GENERATED = {"digital_source_type": ws.DIGITAL_SOURCE_TYPE_AI}
MODIFIED = {"digital_source_type": ws.DIGITAL_SOURCE_TYPE_MODIFIED}
ALGORITHMIC = {"digital_source_type": ws.DIGITAL_SOURCE_TYPE_ALGORITHMIC}


def _picture(fmt="PNG", color=(20, 30, 40), size=(640, 640), mode="RGB", **save):
    from PIL import Image

    out = io.BytesIO()
    Image.new(mode, size, color).save(out, format=fmt, **save)
    return out.getvalue()


def _marked(raw, value=GENERATED, entity="output_image"):
    out = ws.watermark_media_bytes(raw, entity, dict(value))
    assert ws.carries_disclosure(out)
    return out


def _ffmpeg(tmp_path, ext, *args):
    out = tmp_path / f"made.{ext}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args, str(out)], check=True)
    return out.read_bytes()


def _probe(tmp_path, content, ext):
    path = tmp_path / f"probe.{ext}"
    path.write_bytes(content)
    told = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of",
                           "json", str(path)], capture_output=True, check=True)
    return json.loads(told.stdout)


@pytest.fixture()
def voice(monkeypatch, tmp_path):
    """One second of a tone where the platform's voice would speak."""
    asked = []
    spoken = _ffmpeg(tmp_path, "wav", "-f", "lavfi", "-i", "sine=f=440:r=44100:d=1")

    def speak(language):
        asked.append(ai_sign.announcement_language(language))
        return spoken

    monkeypatch.setattr(ai_sign, "_spoken", speak)
    return asked


# ── Which sign ───────────────────────────────────────────────────────────────

def test_which_sign_a_medium_gets():
    assert ai_sign.sign_of(ws.DIGITAL_SOURCE_TYPE_AI, generated=False) == "generated"
    assert ai_sign.sign_of(ws.DIGITAL_SOURCE_TYPE_MODIFIED, generated=False) == "modified"
    # A run made it and the marking did not get in: it is still what a run made.
    assert ai_sign.sign_of(None, generated=True) == "generated"
    # A person's own photograph, and a voice calculated from rules.
    assert ai_sign.sign_of(None, generated=False) is None
    assert ai_sign.sign_of(ws.DIGITAL_SOURCE_TYPE_ALGORITHMIC, generated=True) is None


def test_the_platforms_languages_without_a_voice_hear_english():
    assert ai_sign.announcement_language("de") == "de"
    assert ai_sign.announcement_language("zh-hant") == "en"
    assert ai_sign.announcement_language("he") == "en"
    assert ai_sign.announcement_language("<script>") == "en"
    assert ai_sign.announcement_language(None) == "en"
    assert ai_sign.ANNOUNCEMENTS["de"] == "Diese Tondatei wurde mit KI erzeugt."


def test_the_voice_speaks_every_language_announced():
    from my_app.services.speech_availability import speech_chunk

    assert set(ai_sign.ANNOUNCEMENTS) <= set(speech_chunk().CHUNK_META["supported_languages"])


# ── Pictures ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
@pytest.mark.parametrize("color,ground,ink", [((20, 30, 40), 0, 255), ((235, 235, 225), 255, 28)])
def test_the_chip_stands_bottom_right_and_lets_the_picture_through(fmt, color, ground, ink):
    """Half-transparent black with white letters on a dark ground, the other
    way round on a light one, no wider than a fifth, and nothing elsewhere."""
    from PIL import Image

    raw = _marked(_picture(fmt, color, size=(1000, 1000)))
    out = ai_sign.signed(raw, "generated", "de", "chip")
    x, y, w, h = ai_sign._chip_place(1000, 1000, "generated")
    with Image.open(io.BytesIO(out)) as picture:
        assert (picture.format, picture.size) == (fmt, (1000, 1000))
        shown = picture.convert("RGB")
    beside = shown.getpixel((x + round(h * 0.25), y + h // 2))
    assert all(abs(c - (was + ground) / 2) < 8 for c, was in zip(beside, color))
    letters = shown.crop((x, y, x + w, y + h)).convert("L").getextrema()
    assert abs(letters[1 if ink == 255 else 0] - ink) < 20
    assert w <= 200 and h < 45 and 0 < 1000 - (x + w) < 30 and 0 < 1000 - (y + h) < 30
    for spot in ((10, 10), (500, 500), (990, 10), (x - 5, y + h // 2), (995, 995)):
        assert all(abs(a - b) < 12 for a, b in zip(shown.getpixel(spot), color))
    assert ws.disclosed_source_type(out) == ws.DIGITAL_SOURCE_TYPE_AI


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
@pytest.mark.parametrize("size", [(1000, 1000), (832, 1216)])
def test_the_band_stands_below_and_leaves_the_picture_as_it_is(fmt, size):
    from PIL import Image, ImageChops

    raw = _marked(_picture(fmt, (20, 30, 40), size=size))
    out = ai_sign.signed(raw, "generated", "de", "band")
    with Image.open(io.BytesIO(out)) as picture:
        assert picture.format == fmt and picture.width == size[0]
        band = picture.height - size[1]
        assert 0.05 * size[0] < band < 0.08 * size[1]
        shown = picture.convert("RGB")
    with Image.open(io.BytesIO(raw)) as before:
        # The last rows of a JPEG or WebP share a block with the band.
        rest = (0, 0, size[0], size[1] - (0 if fmt == "PNG" else 16))
        differs = ImageChops.difference(before.convert("RGB").crop(rest), shown.crop(rest))
    assert max(high for _, high in differs.getextrema()) < 8
    strip = shown.crop((0, size[1], size[0], picture.height)).convert("L")
    assert min(strip.crop((0, 4, size[0] // 2, band)).getextrema()) > 240
    ink = strip.point(lambda v: 255 * (v < 90)).getbbox()
    assert ink[0] > size[0] * 0.75 and size[0] - ink[2] < 30
    assert ws.disclosed_source_type(out) == ws.DIGITAL_SOURCE_TYPE_AI


def test_whoever_names_no_form_gets_the_band():
    from PIL import Image

    for form in (None, "", "huge"):
        with Image.open(io.BytesIO(ai_sign.signed(_picture(), "generated", "de", form))) as picture:
            assert picture.height > 640


def test_a_picture_without_marking_gets_it_with_the_sign():
    out = ai_sign.signed(_picture("JPEG"), "modified", "de")
    assert ws.disclosed_source_type(out) == ws.DIGITAL_SOURCE_TYPE_MODIFIED


def test_what_a_png_says_about_itself_goes_along():
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    note = PngInfo()
    note.add_text("parameters", "steps: 20")
    out = ai_sign.signed(_marked(_picture(pnginfo=note, dpi=(300, 300))), "generated", "de")
    with Image.open(io.BytesIO(out)) as picture:
        picture.load()
        assert picture.text["parameters"] == "steps: 20"
        assert round(picture.info["dpi"][0]) == 300


def test_a_transparent_drawing_stays_transparent():
    from PIL import Image

    raw = _marked(_picture(color=(0, 0, 0, 0), mode="RGBA"))
    x, y, w, h = ai_sign._chip_place(640, 640, "generated")
    with Image.open(io.BytesIO(ai_sign.signed(raw, "generated", "de", "chip"))) as picture:
        assert picture.mode == "RGBA"
        assert picture.getpixel((10, 600))[3] == 0
        # Seen on white paper, so the ground counts as light: a white chip.
        beside = picture.getpixel((x + round(h * 0.25), y + h // 2))
        assert min(beside[:3]) > 250 and 120 < beside[3] < 135
    with Image.open(io.BytesIO(ai_sign.signed(raw, "generated", "de", "band"))) as picture:
        assert picture.getpixel((10, 600))[3] == 0
        assert picture.getpixel((10, picture.height - 4)) == (255, 255, 255, 255)


def test_a_photograph_lying_on_its_side_is_signed_upright():
    from PIL import Image

    exif = Image.Exif()
    exif[0x0112] = 6
    out = ai_sign.signed(_picture("JPEG", size=(800, 400), exif=exif), "modified", "de", "chip")
    with Image.open(io.BytesIO(out)) as picture:
        assert picture.size == (400, 800)
        assert picture.getexif().get(0x0112, 1) == 1


@pytest.mark.parametrize("size", [(64, 64), (1, 1), (40, 900), (2000, 90), (3000, 3000)])
@pytest.mark.parametrize("sign", ["generated", "modified"])
def test_both_forms_fit_every_picture(size, sign):
    x, y, w, h = ai_sign._chip_place(*size, sign)
    assert x >= 0 and y >= 0 and w >= 1 and h >= 1
    assert x + w <= size[0] and y + h <= size[1]
    for form in ai_sign.FORMS:
        ai_sign.signed(_marked(_picture(size=size)), sign, "de", form)


def test_an_animated_picture_goes_out_named():
    from PIL import Image

    frames = [Image.new("P", (32, 32), i) for i in (1, 2, 3)]
    out = io.BytesIO()
    frames[0].save(out, format="GIF", save_all=True, append_images=frames[1:])
    content, name = ai_sign.signed_copy(out.getvalue(), "run_1_0.gif", "de", "chip", generated=True)
    assert content == out.getvalue() and name == "run_1_0_ai_generated.gif"


# ── Films ────────────────────────────────────────────────────────────────────

FILMS = {
    "mp4": ("-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"),
    "webm": ("-c:v", "libvpx-vp9", "-c:a", "libopus"),
}


@pytest.mark.parametrize("form", ai_sign.FORMS)
@pytest.mark.parametrize("ext", sorted(FILMS))
def test_a_film_shows_the_sign_over_its_whole_length(tmp_path, ext, form):
    from PIL import Image

    raw = _marked(_ffmpeg(tmp_path, ext, "-f", "lavfi", "-i", "color=c=0x101820:s=320x240:r=10:d=1",
                          "-f", "lavfi", "-i", "sine=d=1", *FILMS[ext]), MODIFIED, "output_video")
    out = ai_sign.signed(raw, "modified", "de", form)
    assert ws.disclosed_source_type(out) == ws.DIGITAL_SOURCE_TYPE_MODIFIED
    before, after = _probe(tmp_path, raw, ext), _probe(tmp_path, out, ext)
    assert [s["codec_type"] for s in after["streams"]] == ["video", "audio"]
    assert before["streams"][1]["codec_name"] == after["streams"][1]["codec_name"]
    assert abs(float(before["format"]["duration"]) - float(after["format"]["duration"])) < 0.15
    x, y, w, h = ai_sign._chip_place(320, 240, "modified")
    taller = after["streams"][0]["height"] - 240
    assert after["streams"][0]["width"] == 320
    assert taller == 0 if form == "chip" else 20 <= taller <= 30
    path = tmp_path / f"out.{ext}"
    path.write_bytes(out)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), str(tmp_path / "f%02d.png")],
                   check=True)
    frames = sorted(tmp_path.glob("f*.png"))
    assert len(frames) == 10
    for frame in frames:
        with Image.open(frame) as shown:
            shown = shown.convert("RGB")
            assert max(shown.getpixel((20, 200))) < 60
            if form == "chip":
                assert shown.crop((x, y, x + w, y + h)).convert("L").getextrema()[1] > 180
            else:
                assert max(shown.crop((0, 0, 320, 232)).convert("L").getextrema()) < 60
                assert min(shown.getpixel((20, 240 + taller // 2))) > 220


# ── Sounds ───────────────────────────────────────────────────────────────────

SOUNDS = {
    "wav": ("-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le"),
    "mp3": ("-ar", "44100", "-ac", "2", "-b:a", "128k"),
    "flac": ("-ar", "32000", "-ac", "1"),
    "ogg": ("-ar", "44100", "-ac", "2", "-c:a", "libvorbis"),
    "m4a": ("-ar", "44100", "-ac", "1", "-c:a", "aac"),
    "webm": ("-ar", "48000", "-ac", "1", "-c:a", "libopus"),
}


def test_a_film_that_lies_on_its_side_has_the_sign_where_it_is_seen(tmp_path):
    lying = tmp_path / "lying.mp4"
    lying.write_bytes(_ffmpeg(tmp_path, "mp4", "-f", "lavfi", "-i", "color=gray:s=1280x704:d=1:r=8",
                              "-pix_fmt", "yuv420p"))
    turned = tmp_path / "turned.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-display_rotation", "90", "-i", str(lying),
                    "-c", "copy", str(turned)], check=True)
    out, name = ai_sign.signed_copy(turned.read_bytes(), "a.mp4", "de", "chip", generated=True)
    film = _probe(tmp_path, out, "mp4")["streams"][0]
    assert (film["width"], film["height"], name) == (704, 1280, "a.mp4")
    x, y, w, h = ai_sign._chip_place(704, 1280, ai_sign.GENERATED)
    corner = _corner(tmp_path, out, f"crop={w}:{h}:{x}:{y}")
    assert max(corner) - min(corner) > 100


@pytest.mark.parametrize("form", ai_sign.FORMS)
def test_a_film_of_odd_size_gets_the_sign(tmp_path, form):
    raw = _ffmpeg(tmp_path, "mp4", "-f", "lavfi", "-i", "color=gray:s=641x361:d=1:r=8",
                  "-pix_fmt", "yuv444p")
    out, name = ai_sign.signed_copy(raw, "a.mp4", "de", form, generated=True)
    film = _probe(tmp_path, out, "mp4")["streams"][0]
    assert (film["width"], name) == (640, "a.mp4") and film["height"] % 2 == 0
    assert film["height"] == 360 if form == "chip" else 380 < film["height"] < 400


@pytest.mark.parametrize("form", ["chip", "band"])
def test_a_webm_of_odd_size_gets_the_sign(tmp_path, form):
    raw = _ffmpeg(tmp_path, "webm", "-f", "lavfi", "-i", "color=gray:s=641x361:d=1:r=8",
                  "-pix_fmt", "yuv420p", "-c:v", "libvpx-vp9")
    out, name = ai_sign.signed_copy(raw, "a.webm", "de", form, generated=True)
    film = _probe(tmp_path, out, "webm")["streams"][0]
    assert (film["width"], film["pix_fmt"], name) == (641, "yuv420p", "a.webm")
    assert film["height"] == 361 if form == "chip" else 380 < film["height"] < 400


def _corner(tmp_path, content, crop):
    path = tmp_path / "corner.mp4"
    path.write_bytes(content)
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1", "-vf",
                           f"{crop},format=gray", "-f", "rawvideo", "-"],
                          capture_output=True, check=True).stdout


def test_a_player_that_asks_piece_by_piece_has_it_written_once(tmp_path, monkeypatch):
    raw = _ffmpeg(tmp_path, "mp4", "-f", "lavfi", "-i", "color=gray:s=320x320:d=1:r=8")
    made = []
    real = ai_sign._sign_container
    monkeypatch.setattr(ai_sign, "_sign_container", lambda *a: made.append(a[1:]) or real(*a))
    first = ai_sign.signed(raw, ai_sign.GENERATED, "de")
    assert ai_sign.signed(raw, ai_sign.GENERATED, "de") == first
    ai_sign.signed(raw, ai_sign.MODIFIED, "de")
    ai_sign.signed(raw, ai_sign.MODIFIED, "de", "chip")
    assert [(sign, form) for sign, _, form in made] == [
        (ai_sign.GENERATED, "band"), (ai_sign.MODIFIED, "band"), (ai_sign.MODIFIED, "chip")]


@pytest.mark.parametrize("ext", sorted(SOUNDS))
def test_a_sound_begins_with_the_announcement(tmp_path, voice, ext):
    """One second spoken, half a second of silence, then the piece."""
    raw = _marked(_ffmpeg(tmp_path, ext, "-f", "lavfi", "-i", "sine=f=880:d=2", *SOUNDS[ext]),
                  GENERATED, "output_audio")
    out, name = ai_sign.signed_copy(raw, f"run_1.{ext}", "de", "band", generated=True)
    assert voice == ["de"] and name == f"run_1.{ext}"
    assert ws.disclosed_source_type(out) == ws.DIGITAL_SOURCE_TYPE_AI
    before, after = _probe(tmp_path, raw, ext), _probe(tmp_path, out, ext)
    for key in ("codec_name", "sample_rate", "channels"):
        assert before["streams"][0][key] == after["streams"][0][key], key
    longer = float(after["format"]["duration"]) - float(before["format"]["duration"])
    assert abs(longer - 1.5) < 0.15


def test_a_sound_without_a_voice_goes_out_named(monkeypatch, tmp_path):
    def silent(_language):
        raise ai_sign.SignError("the platform's voice is switched off")

    monkeypatch.setattr(ai_sign, "_spoken", silent)
    raw = _marked(_ffmpeg(tmp_path, "mp3", "-f", "lavfi", "-i", "sine=d=1"), GENERATED,
                  "output_audio")
    out, name = ai_sign.signed_copy(raw, "run_1.mp3", "de", "band", generated=True)
    assert out == raw and name == "run_1_ai_generated.mp3"


def test_a_voice_calculated_from_rules_is_not_announced(tmp_path, voice):
    raw = _marked(_ffmpeg(tmp_path, "wav", "-f", "lavfi", "-i", "sine=d=1"), ALGORITHMIC,
                  "output_audio")
    assert ai_sign.signed_copy(raw, "a.wav", "de", "band", generated=True) == (raw, "a.wav")
    assert voice == []


def test_the_announcement_is_spoken_once_per_language(monkeypatch):
    import config
    from my_app.services import supertonic_backend

    said = []

    class Backend:
        default_voice = "F1"

        async def synthesize(self, text, language=None, voice=None):
            said.append((text, language, voice))
            return (b"RIFF", 0, voice, None, "m")

    monkeypatch.setattr(config, "SUPERTONIC_ENABLED", True)
    monkeypatch.setattr(supertonic_backend, "get_supertonic_backend", lambda: Backend())
    monkeypatch.setattr(ai_sign, "_spoken_kept", {})
    for language in ("de", "de", "he", "en"):
        assert ai_sign._spoken(language) == b"RIFF"
    assert said == [(ai_sign.ANNOUNCEMENTS["de"], "de", "F1"),
                    (ai_sign.ANNOUNCEMENTS["en"], "en", "F1")]


def test_a_voice_that_failed_is_not_asked_again_at_once(monkeypatch):
    from my_app.services import supertonic_backend

    asked = []

    class Silent:
        default_voice = "v"

        async def synthesize(self, *_, **__):
            asked.append(1)
            raise RuntimeError("no model")

    monkeypatch.setattr("config.SUPERTONIC_ENABLED", True)
    monkeypatch.setattr(supertonic_backend, "get_supertonic_backend", Silent)
    monkeypatch.setattr(ai_sign, "_spoken_kept", {})
    monkeypatch.setattr(ai_sign, "_spoken_again", {})
    with pytest.raises(RuntimeError):
        ai_sign._spoken("de")
    with pytest.raises(ai_sign.SignError):
        ai_sign._spoken("de")
    assert len(asked) == 1


def test_the_voice_loads_for_two_requests_at_once(monkeypatch):
    """Each request runs an event loop of its own; whoever waits for the model
    in one of them has to be woken by the other."""
    import asyncio
    import threading
    import time
    import types

    from my_app.services import supertonic_backend

    loaded = []

    class TTS:
        def __init__(self, **_):
            time.sleep(0.4)
            loaded.append(1)

    monkeypatch.setitem(sys.modules, "supertonic", types.SimpleNamespace(TTS=TTS))
    backend = supertonic_backend.SupertonicBackend()
    asks = [threading.Thread(target=lambda: asyncio.run(backend._get_tts()), daemon=True) for _ in range(4)]
    for ask in asks:
        ask.start()
        time.sleep(0.05)
    for ask in asks:
        ask.join(timeout=5)
    assert not any(ask.is_alive() for ask in asks) and len(loaded) == 1


def test_a_sound_that_cannot_be_announced_is_marked_all_the_same(monkeypatch, tmp_path):
    monkeypatch.setattr("config.SUPERTONIC_ENABLED", False)
    monkeypatch.setattr(ai_sign, "_spoken_kept", {})
    raw = _ffmpeg(tmp_path, "wav", "-f", "lavfi", "-i", "sine=f=220:d=1")
    out, name = ai_sign.signed_copy(raw, "loop.wav", "de", "band", generated=True)
    assert ws.carries_disclosure(out) and name == "loop_ai_generated.wav"


# ── The marking for an edited picture ────────────────────────────────────────

def test_a_second_writer_leaves_the_value_that_is_there():
    """The Canvas stores what a run made and says nothing about its origin."""
    for value in (MODIFIED, ALGORITHMIC):
        raw = _marked(_picture(), value)
        again = ws.watermark_media_bytes(raw, "generation", {"model": "t"})
        assert ws.disclosed_source_type(again) == value["digital_source_type"]
    assert ws.disclosed_source_type(ws.watermark_media_bytes(
        _marked(_picture(), MODIFIED), "output_image", dict(GENERATED))
    ) == ws.DIGITAL_SOURCE_TYPE_AI


def _recorder(tmp_path, monkeypatch, own):
    from my_app.services import pipeline_recorder as pr
    from my_app.utils import media_ref

    monkeypatch.setattr(media_ref, "is_own_picture", lambda ref, *, level: ref in own)
    recorder = pr.LivePipelineRecorder(run_id="run_1766400000000_abcdef", config_name="t",
                                       safety_level="adult", base_path=tmp_path)
    monkeypatch.setattr(recorder, "_save_metadata", lambda *a, **k: None)
    return recorder


def _stored(recorder, entity, content, **metadata):
    name = recorder.save_entity(entity, content, metadata=metadata)
    return ws.disclosed_source_type((recorder.final_folder / name).read_bytes())


def test_what_a_run_makes_of_somebodys_picture_is_marked_as_edited(tmp_path, monkeypatch):
    recorder = _recorder(tmp_path, monkeypatch, {"mine"})
    recorder.record_input_pictures([{"key": "input_image", "ref": "mine"}])
    assert _stored(recorder, "output_image", _picture()) == ws.DIGITAL_SOURCE_TYPE_MODIFIED
    # A view of a 3D model shows nobody's photograph; a 3D model is no picture.
    assert _stored(recorder, "output_image", _picture(),
                   backend="blender_preview") == ws.DIGITAL_SOURCE_TYPE_AI
    # The next generation of the run takes a generated picture in, the one
    # after it none.
    recorder.record_input_pictures([{"key": "input_image", "ref": "made"}])
    assert _stored(recorder, "output_image", _picture()) == ws.DIGITAL_SOURCE_TYPE_AI
    recorder.record_input_pictures([{"key": "input_image", "ref": "mine"}])
    recorder.record_input_pictures([])
    assert _stored(recorder, "output_image", _picture()) == ws.DIGITAL_SOURCE_TYPE_AI


def test_whose_picture_a_reference_names(tmp_path, monkeypatch):
    import base64

    from my_app.utils import media_ref

    upload, made, edited = (tmp_path / f"{n}.png" for n in ("upload", "made", "edited"))
    upload.write_bytes(_picture())
    made.write_bytes(_marked(_picture()))
    edited.write_bytes(_marked(_picture(), MODIFIED))
    monkeypatch.setattr(media_ref, "resolve_media_ref",
                        lambda ref, *, level: tmp_path / f"{ref}.png")
    monkeypatch.setattr(media_ref, "_run_holding", lambda path: None)
    own = lambda ref: media_ref.is_own_picture(ref, level="adult")  # noqa: E731
    assert own("upload") and own("edited")
    assert not own("made") and not own("gone")
    assert own("data:image/png;base64," + base64.b64encode(_picture()).decode())
    # What a run stored is the run's own, also where the marking did not get in.
    monkeypatch.setattr(media_ref, "_run_holding", lambda path: tmp_path)
    assert not own("upload") and own("edited")


# ── The routes ───────────────────────────────────────────────────────────────

@pytest.fixture()
def answers(tmp_path):
    """`signed_answer` in a request, for a file of this content."""
    from flask import Flask

    app = Flask(__name__)

    def ask(content, query="", entity_type="output_image", name="run_1_0.png"):
        path = tmp_path / name
        path.write_bytes(content)
        with app.test_request_context(f"/x{query}"):
            answer = ai_sign.signed_answer(path, "image/png", name, entity_type=entity_type)
            if answer is None:
                return None
            answer.direct_passthrough = False
            assert path.read_bytes() == content
            return answer.get_data(), answer.headers

    return ask


def test_a_route_signs_only_where_it_was_asked(answers):
    raw = _marked(_picture())
    assert answers(raw) is None
    body, headers = answers(raw, "?sign=de")
    assert body != raw and ws.carries_disclosure(body)
    assert headers["Cache-Control"] == "no-store"
    assert "run_1_0.png" in headers["Content-Disposition"]
    chip, band = (answers(raw, f"?sign=de&form={form}")[0] for form in ai_sign.FORMS)
    assert chip != band and band == body


def test_a_photograph_gets_no_sign_and_an_upload_that_is_marked_does(answers):
    photo = _picture("JPEG")
    assert answers(photo, "?sign=de", entity_type="upload")[0] == photo
    assert answers(photo, "?sign=de", entity_type="input_image")[0] == photo
    # A generated picture brought back as an upload says what it is.
    raw = _marked(_picture())
    assert answers(raw, "?sign=de", entity_type="upload")[0] != raw


def test_a_file_without_a_place_for_the_sign_says_it_in_its_name(answers):
    glb = b"glTF\x02\x00\x00\x00\x0c\x00\x00\x00"
    body, headers = answers(glb, "?sign=de", entity_type="output_3d", name="run_1.glb")
    assert body == glb and "run_1_ai_generated.glb" in headers["Content-Disposition"]


def test_the_page_can_have_bytes_signed(voice):
    from flask import Flask

    from my_app.routes.media_routes import media_bp

    app = Flask(__name__)
    app.register_blueprint(media_bp)
    client = app.test_client()
    raw = _marked(_picture())
    answer = client.post("/api/media/sign", data={
        "file": (io.BytesIO(raw), "blob", "image/png"), "language": "de", "form": "chip"})
    assert answer.status_code == 200 and answer.mimetype == "image/png"
    assert answer.data != raw and ws.carries_disclosure(answer.data)
    assert answer.data == ai_sign.signed(raw, "generated", "de", "chip")
    assert client.post("/api/media/sign", data={}).status_code == 400
