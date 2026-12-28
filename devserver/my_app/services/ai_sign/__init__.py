"""The visible sign and the spoken announcement on a medium an AI made (EU AI Act Art. 50).

What a run made carries a machine-readable marking in its bytes, whatever the
course leader has set (services/watermark_service.py). A course leader can have
it carried where people see and hear it as well (`User.ai_sign`, project lead
2026-12-23): "AI GENERATED" or "AI MODIFIED" as a chip in the picture at the
bottom right or on a band below it, and in front of a sound the platform's
voice saying that an AI made it.

It goes into the copy somebody takes home, on its way out. The stored file
stays as the model made it, because the platform goes on working with it: the
next run reads it, a loop in the Canvas reads it, a favourite brings it back.
On the platform the page shows it at the card (components/AiSign.vue).

The letters are those of the icons the EU publishes with the Code of Practice
on Transparency of AI-generated Content (June 2026, Annex 1), "publicly
available for everyone to use freely", without the pill they stand on there:
https://digital-strategy.ec.europa.eu/en/policies/eu-icons-labelling-ai-generated-content

A copy the sign could not be put into goes out all the same, and its name says
`_ai_generated` instead (rule of the project lead, 2026-11-14).
"""
import asyncio
import functools
import hashlib
import io
import json
import logging
import math
import shutil
import struct
import subprocess
import tempfile
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from my_app.services.watermark_service import (
    DIGITAL_SOURCE_TYPE_AI,
    DIGITAL_SOURCE_TYPE_ALGORITHMIC,
    DIGITAL_SOURCE_TYPE_MODIFIED,
    _detect_audio_format,
    _riff_chunks,
    _sniff_media_kind,
    _video_suffix,
    carries_disclosure,
    disclosed_source_type,
    is_generated_medium,
    plain_filename,
    unmarked_filename,
    watermark_media_bytes,
)

logger = logging.getLogger(__name__)

GENERATED = "generated"
MODIFIED = "modified"

#: The two forms a course leader chooses between (`User.ai_sign`).
CHIP = "chip"
BAND = "band"
FORMS = (CHIP, BAND)

#: What the page asks a media address with: `?sign=<language of the interface>`
#: and `&form=chip|band`.
SIGN_PARAM = "sign"
FORM_PARAM = "form"

#: More pixels than any picture of the platform has; one of them costs more
#: memory here than the machine should give for a sign.
_PICTURE_PIXELS = 64_000_000

# The height of the letters, as a share of the side a square of the same area
# has: the size of a picture credit, as legible on a tall or a wide picture.
# Never under the number of pixels below which they cannot be read, and never
# wider than the share of the picture.
_LETTERS_HEIGHT = 0.018
_LETTERS_MIN_HEIGHT = 8
_LETTERS_MAX_WIDTH = 0.6
# Everything around the letters, in heights of theirs.
_MARGIN = 1.2           # from the edges of the picture or of the band
_CHIP_PAD = (0.85, 0.6)  # beside and above the letters
_BAND_HEIGHT = 3.2
#: How much of the picture the ground of the chip covers.
_CHIP_OPACITY = 0.5

# The pause between the announcement and the piece, in seconds.
_PAUSE_SECONDS = 0.5

#: What the voice says in front of a sound, by the language of the interface.
#: The platform's languages the voice does not speak (Hebrew, Chinese) are not
#: here and hear the English sentence: the Code of Practice names the language
#: of the content or English (Measure 1.1). A page sends a language, never a
#: text.
ANNOUNCEMENTS: Dict[str, str] = {
    "de": "Diese Tondatei wurde mit KI erzeugt.",
    "en": "This audio file was generated with AI.",
    "fr": "Ce fichier audio a été généré par intelligence artificielle.",
    "es": "Este archivo de audio se ha generado con inteligencia artificial.",
    "tr": "Bu ses dosyası yapay zekâ ile oluşturulmuştur.",
    "ko": "이 오디오 파일은 인공지능으로 생성되었습니다.",
    "uk": "Цей аудіофайл створено за допомогою штучного інтелекту.",
    "bg": "Този аудиофайл е създаден с изкуствен интелект.",
    "ar": "تم إنشاء هذا الملف الصوتي بواسطة الذكاء الاصطناعي.",
}


class SignError(RuntimeError):
    """The sign could not be put into this medium; the message says why."""


# ---------------------------------------------------------------------------
# Which sign a medium gets
# ---------------------------------------------------------------------------
def sign_of(source_type: Optional[str], *, generated: bool) -> Optional[str]:
    """The sign for a medium whose marking says `source_type`, or None.

    `generated` says whether the medium is known to be what a run made. A
    medium a person brought in has the marking alone to go by: without one it
    is a photograph or a drawing of theirs, and it gets no sign. A voice
    calculated from rules (`algorithmicMedia`, eSpeak NG) was made by no AI
    and gets none either.
    """
    if source_type == DIGITAL_SOURCE_TYPE_MODIFIED:
        return MODIFIED
    if source_type == DIGITAL_SOURCE_TYPE_ALGORITHMIC:
        return None
    if source_type == DIGITAL_SOURCE_TYPE_AI or generated:
        return GENERATED
    return None


def announcement_language(language: Any) -> str:
    """The language the announcement is spoken in for this interface."""
    code = str(language or "").strip().lower().split("-")[0]
    return code if code in ANNOUNCEMENTS else "en"


# ---------------------------------------------------------------------------
# The chip and the band
# ---------------------------------------------------------------------------
@functools.lru_cache(maxsize=2)
def _letters(sign: str):
    from PIL import Image

    with Image.open(Path(__file__).with_name(f"ai_{sign}.png")) as letters:
        return letters.convert("RGBA").getchannel("A")


def _letters_size(width: int, height: int, sign: str) -> Tuple[int, int]:
    """Width and height of the letters in a picture of this size."""
    shape = _letters(sign)
    ratio = shape.width / shape.height
    tall = max(math.sqrt(width * height) * _LETTERS_HEIGHT, _LETTERS_MIN_HEIGHT)
    tall = min(tall, width * _LETTERS_MAX_WIDTH / ratio)
    return max(1, round(tall * ratio)), max(1, round(tall))


def _chip_place(width: int, height: int, sign: str) -> Tuple[int, int, int, int]:
    """Where the chip stands in a picture of this size, bottom right: (x, y, w, h)."""
    letters_w, tall = _letters_size(width, height, sign)
    w = min(width, letters_w + 2 * round(tall * _CHIP_PAD[0]))
    h = min(height, tall + 2 * round(tall * _CHIP_PAD[1]))
    margin = round(tall * _MARGIN)
    return max(0, width - w - margin), max(0, height - h - margin), w, h


def _chip(size: Tuple[int, int], letters: Tuple[int, int], sign: str, brightness: float):
    """White letters on half-transparent black, on a light picture black
    letters on half-transparent white."""
    from PIL import Image, ImageDraw

    ground, ink = ((255, 255, 255), (29, 29, 27)) if brightness >= 128 else ((0, 0, 0), (255, 255, 255))
    # Drawn four times as large: Pillow draws a round end without smoothing it.
    pill = Image.new("L", (size[0] * 4, size[1] * 4), 0)
    ImageDraw.Draw(pill).rounded_rectangle(
        (0, 0, pill.width - 1, pill.height - 1), radius=pill.height / 2,
        fill=round(255 * _CHIP_OPACITY))
    chip = Image.new("RGBA", size, ground + (0,))
    chip.putalpha(pill.resize(size, Image.LANCZOS))
    chip.alpha_composite(_inked(letters, sign, ink),
                         ((size[0] - letters[0]) // 2, (size[1] - letters[1]) // 2))
    return chip


def _inked(letters: Tuple[int, int], sign: str, ink: Tuple[int, int, int]):
    from PIL import Image

    written = Image.new("RGBA", letters, ink + (0,))
    written.putalpha(_letters(sign).resize(letters, Image.LANCZOS))
    return written


def _band(width: int, height: int, sign: str):
    """The band a picture of this size gets below it: white, with black
    letters at its right end."""
    from PIL import Image

    letters = _letters_size(width, height, sign)
    band = Image.new("RGBA", (width, max(1, round(letters[1] * _BAND_HEIGHT))), (255, 255, 255, 255))
    margin = round(letters[1] * _MARGIN)
    band.alpha_composite(_inked(letters, sign, (29, 29, 27)),
                         (max(0, width - letters[0] - margin), (band.height - letters[1]) // 2))
    return band


# ---------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------
#: The chunks of a PNG that go over into the copy: what says something about
#: the picture and does not depend on how its pixels are stored.
_PNG_CARRIED = (b"tEXt", b"zTXt", b"iTXt", b"pHYs", b"iCCP", b"cHRM", b"gAMA", b"sRGB",
                b"cICP", b"tIME")
_PNG_HEAD = b"\x89PNG\r\n\x1a\n"


def _png_chunks(content: bytes) -> List[Tuple[bytes, bytes]]:
    """The chunks of a PNG, each with its whole bytes."""
    chunks, pos = [], len(_PNG_HEAD)
    while pos + 12 <= len(content):
        end = pos + 12 + struct.unpack(">I", content[pos:pos + 4])[0]
        if end > len(content):
            break
        chunks.append((content[pos + 4:pos + 8], content[pos:end]))
        pos = end
    return chunks


def _sign_picture(content: bytes, sign: str, form: str) -> bytes:
    from PIL import Image, ImageOps, ImageStat

    with Image.open(io.BytesIO(content)) as opened:
        fmt = (opened.format or "").upper()
        if int(getattr(opened, "n_frames", 1) or 1) > 1:
            raise SignError(f"{fmt} with several frames")
        if fmt not in ("PNG", "JPEG", "WEBP"):
            raise SignError(f"no writer for {fmt or 'this picture'}")
        if opened.width * opened.height > _PICTURE_PIXELS:
            raise SignError(f"{opened.width} x {opened.height} pixels")
        if opened.mode[:1] in ("I", "F"):
            raise SignError(f"pixels of mode {opened.mode}")
        opened.load()
        # A camera stores the picture lying and says which way is up; the copy
        # stands upright, so that the sign stands bottom right for whoever looks.
        turned = opened.getexif().get(0x0112, 1) not in (0, 1)
        picture = ImageOps.exif_transpose(opened) if turned else opened.copy()
    info = dict(picture.info or {})
    # A colour profile holds for the pixels it was made for: not for a grey or
    # a CMYK picture that becomes RGB here.
    profile = info.get("icc_profile") if picture.mode in ("RGB", "RGBA", "P") else None

    clear = picture.mode in ("RGBA", "LA", "PA") or "transparency" in info
    picture = picture.convert("RGBA" if clear else "RGB")
    if form == CHIP:
        x, y, w, h = _chip_place(picture.width, picture.height, sign)
        ground = picture.crop((x, y, x + w, y + h))
        if clear:
            paper = Image.new("RGBA", ground.size, (255, 255, 255, 255))
            ground = Image.alpha_composite(paper, ground)
        chip = _chip((w, h), _letters_size(picture.width, picture.height, sign), sign,
                     ImageStat.Stat(ground.convert("L")).mean[0])
        if clear:
            picture.alpha_composite(chip, (x, y))
        else:
            picture.paste(chip, (x, y), chip)
    else:
        band = _band(picture.width, picture.height, sign).convert(picture.mode)
        longer = Image.new(picture.mode, (picture.width, picture.height + band.height))
        longer.paste(picture, (0, 0))
        longer.paste(band, (0, picture.height))
        picture = longer

    picture.info = {}
    out = io.BytesIO()
    if fmt == "PNG":
        picture.save(out, format="PNG")
        drawn = _png_chunks(out.getvalue())
        carried = [raw for kind, raw in _png_chunks(content)
                   if kind in _PNG_CARRIED and (kind != b"iCCP" or profile)]
        return _PNG_HEAD + drawn[0][1] + b"".join(carried) + b"".join(raw for _, raw in drawn[1:])
    kept: Dict[str, Any] = {}
    if profile:
        kept["icc_profile"] = profile
    for key in ("exif", "xmp"):
        if info.get(key):
            kept[key] = info[key]
    if fmt == "JPEG":
        picture.save(out, format="JPEG", quality=95, subsampling=0, **kept)
    else:
        picture.save(out, format="WEBP", lossless=True, quality=100, **kept)
    return out.getvalue()


# ---------------------------------------------------------------------------
# Films and sounds
# ---------------------------------------------------------------------------
#: So many films and sounds are written at once; the next one waits. A course
#: that takes its films home together shares the machine with the runs.
_WRITERS = threading.BoundedSemaphore(4)
#: Seconds a call may take, below the 125 the tunnel waits for an answer.
_LONGEST = 110

#: The last signed films and sounds. A player asks for one file in several
#: pieces, and each of them would have it written anew.
_written: "OrderedDict[Tuple[bytes, str, str, str], bytes]" = OrderedDict()
_written_lock = threading.Lock()
_WRITTEN_KEPT, _WRITTEN_BYTES = 8, 32 * 1024 * 1024


def _written_once(content: bytes, sign: str, language: str, form: str) -> bytes:
    key = (hashlib.sha256(content).digest(), sign, language, form)
    with _written_lock:
        if key in _written:
            _written.move_to_end(key)
            return _written[key]
    with _WRITERS:
        out = _marked(_sign_container(content, sign, language, form), sign)
    if len(out) <= _WRITTEN_BYTES:
        with _written_lock:
            _written[key] = out
            while len(_written) > _WRITTEN_KEPT:
                _written.popitem(last=False)
    return out


def _run(cmd: List[str]) -> bytes:
    done = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=_LONGEST)
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", errors="replace").strip()
        raise SignError(f"{cmd[0]} answered {done.returncode}: {said[-400:]}")
    return done.stdout


def _streams(path: Path) -> Tuple[Optional[dict], Optional[dict], dict]:
    """The first picture stream, the first sound stream and the container."""
    told = json.loads(_run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                            "-of", "json", str(path)]) or b"{}")
    found: Dict[str, dict] = {}
    for stream in told.get("streams", []):
        found.setdefault(stream.get("codec_type"), stream)
    return found.get("video"), found.get("audio"), told.get("format", {})


def _shown_size(film: dict) -> Tuple[int, int]:
    """Width and height as a player shows them: ffmpeg turns a film that lies
    on its side before anything is laid over it."""
    width, height = int(film["width"]), int(film["height"])
    turned = next((side["rotation"] for side in film.get("side_data_list") or []
                   if "rotation" in side), 0)
    return (height, width) if round(abs(float(turned))) % 180 == 90 else (width, height)


def _sign_film(folder: Path, source: Path, film: dict, sign: str, form: str) -> bytes:
    width, height = _shown_size(film)
    drawn = folder / "sign.png"
    if form == CHIP:
        x, y, w, h = _chip_place(width, height, sign)
        # The chip keeps one tone over the whole length, so the ground is the
        # corner of every frame together: one grey pixel per frame.
        corner = _run(["ffmpeg", "-v", "error", "-i", str(source), "-map", "0:v:0",
                       "-vf", f"crop={w}:{h}:{x}:{y},scale=1:1:flags=area,format=gray",
                       "-f", "rawvideo", "-"])
        if not corner:
            raise SignError("no frame could be read")
        _chip((w, h), _letters_size(width, height, sign), sign, sum(corner) / len(corner)).save(drawn)
        laid = f"[0:v:0][1:v]overlay={x}:{y}"
    else:
        band = _band(width, height, sign)
        band.save(drawn)
        # Where two pixels share one colour value, `pad` knows even sizes alone.
        whole = "format=yuv444p," if width % 2 or height % 2 else ""
        laid = (f"[0:v:0]{whole}pad={width}:{height + band.height}:0:0:white[longer];"
                f"[longer][1:v]overlay=0:{height}")
        height += band.height

    target = folder / f"signed{source.suffix}"
    if source.suffix == ".webm":
        writer = ["-c:v", "libvpx-vp9", "-crf", "24", "-b:v", "0", "-row-mt", "1",
                  "-deadline", "good", "-cpu-used", "4"]
    else:
        writer = ["-c:v", "libx264", "-crf", "17", "-preset", "fast", "-pix_fmt", "yuv420p"]
        if width % 2 or height % 2:
            # This format has no odd sizes: the last row or column goes.
            laid += f",crop={width // 2 * 2}:{height // 2 * 2}:0:0"
    flags = (["-movflags", "use_metadata_tags+faststart"]
             if source.suffix in (".mp4", ".mov") else [])
    _run(["ffmpeg", "-y", "-v", "error", "-i", str(source), "-i", str(drawn),
          "-filter_complex", f"{laid}[film]",
          "-map", "[film]", "-map", "0:a?", "-map_metadata", "0",
          *writer, "-c:a", "copy", *flags, str(target)])
    return target.read_bytes()


def _sound_writer(fmt: str, sound: dict, container: dict) -> List[str]:
    """The codec the piece came in, at no less than the bit rate it had."""
    codec = sound.get("codec_name") or ""
    if fmt == "wav":
        return ["-c:a", codec if codec.startswith("pcm_") else "pcm_s16le"]
    if fmt == "flac" or codec == "flac":
        return ["-c:a", "flac"]
    if codec == "alac":
        return ["-c:a", "alac"]
    try:
        rate = int(sound.get("bit_rate") or container.get("bit_rate") or 0)
    except ValueError:
        rate = 0
    rate = f"{min(max(rate, 192_000), 320_000) // 1000}k"
    if fmt == "mp3":
        return ["-c:a", "libmp3lame", "-b:a", rate]
    if fmt in ("ogg", "webm"):
        return (["-c:a", "libvorbis", "-q:a", "7"] if codec == "vorbis"
                else ["-c:a", "libopus", "-b:a", rate])
    return ["-c:a", "aac", "-b:a", rate]


def _announce(folder: Path, source: Path, fmt: str, sound: dict, container: dict,
              language: str) -> bytes:
    """The announcement, a short pause and the piece, in the piece's own format."""
    spoken = folder / "spoken.wav"
    spoken.write_bytes(_spoken(language))
    target = folder / f"signed.{fmt}"
    rate = int(sound.get("sample_rate") or 44100)
    channels = int(sound.get("channels") or 1)
    layout = sound.get("channel_layout") or {1: "mono", 2: "stereo"}.get(channels, f"{channels}c")
    shape = f"aformat=sample_fmts=flt:sample_rates={rate}:channel_layouts={layout}"
    # One voice on both sides, at the level it was spoken at.
    both = "pan=stereo|c0=c0|c1=c0," if layout == "stereo" else ""
    flags = ["-movflags", "use_metadata_tags+faststart"] if fmt == "m4a" else []
    _run(["ffmpeg", "-y", "-v", "error", "-i", str(spoken), "-i", str(source),
          "-filter_complex",
          f"[0:a]{both}{shape},apad=pad_dur={_PAUSE_SECONDS}[spoken];"
          f"[1:a:0]{shape}[piece];[spoken][piece]concat=n=2:v=0:a=1[whole]",
          "-map", "[whole]", "-map_metadata", "1", *_sound_writer(fmt, sound, container),
          *flags, str(target)])
    signed = target.read_bytes()
    if fmt == "wav":
        signed = _with_xmp_of(source.read_bytes(), signed)
    return signed


def _with_xmp_of(original: bytes, copy: bytes) -> bytes:
    """`copy` with the XMP chunk of `original`: a WAV keeps the value of the
    marking there, and ffmpeg writes no such chunk."""
    packet = next((original[start:end] for kind, start, end in _riff_chunks(original) or []
                   if kind == b"_PMX"), b"")
    if not packet or _riff_chunks(copy) is None:
        return copy
    body = copy[12:] + packet + b"\x00" * (len(packet) % 2)
    return b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body


_spoken_lock = threading.Lock()
_spoken_kept: Dict[str, bytes] = {}
#: When a voice that failed is tried again, so that a course does not wait for
#: the same failure one after another.
_spoken_again: Dict[str, float] = {}


def _spoken(language: str) -> bytes:
    """The announcement as WAV, spoken once per language while the server runs.
    The voice runs on the CPU (services/supertonic_backend.py)."""
    from config import SUPERTONIC_ENABLED

    code = announcement_language(language)
    with _spoken_lock:
        if code not in _spoken_kept:
            if not SUPERTONIC_ENABLED:
                raise SignError("the platform's voice is switched off")
            if time.monotonic() < _spoken_again.get(code, 0):
                raise SignError("the platform's voice failed less than a minute ago")
            from my_app.services.supertonic_backend import get_supertonic_backend

            try:
                backend = get_supertonic_backend()
                _spoken_kept[code] = asyncio.run(backend.synthesize(
                    ANNOUNCEMENTS[code], language=code, voice=backend.default_voice))[0]
            except Exception:
                _spoken_again[code] = time.monotonic() + 60
                raise
        return _spoken_kept[code]


def _sign_container(content: bytes, sign: str, language: str, form: str) -> bytes:
    """A film or a sound. A WebM without a picture is a sound: the streams
    say which it is, not the container."""
    fmt = _detect_audio_format(content)
    suffix = f".{fmt}" if fmt in ("wav", "mp3", "flac", "ogg") else _video_suffix(content)
    folder = Path(tempfile.mkdtemp(prefix="ai_sign_"))
    try:
        source = folder / f"piece{suffix}"
        source.write_bytes(content)
        film, sound, container = _streams(source)
        # The cover of a song is a picture stream and no film.
        if film and suffix not in (".wav", ".mp3", ".flac", ".ogg") \
                and not (film.get("disposition") or {}).get("attached_pic"):
            return _sign_film(folder, source, film, sign, form)
        if not sound:
            raise SignError("neither a film nor a sound")
        return _announce(folder, source, {".mp4": "m4a", ".mov": "m4a"}.get(suffix, suffix[1:]),
                         sound, container, language)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# ---------------------------------------------------------------------------
# What the routes call
# ---------------------------------------------------------------------------
def signed(content: bytes, sign: str, language: Any, form: Any = BAND) -> bytes:
    """The medium with its sign in it. Raises SignError where it has no place
    for one (a 3D model, a MIDI file, an animated picture) or it failed."""
    kind = _sniff_media_kind(content)
    form = CHIP if form == CHIP else BAND
    try:
        if kind == "image":
            out = _sign_picture(content, sign, form)
        elif kind in ("video", "audio"):
            out = _written_once(content, sign, announcement_language(language), form)
        else:
            raise SignError(f"no place for a sign in {kind or 'this format'}")
    except SignError:
        raise
    except Exception as e:
        raise SignError(f"{type(e).__name__}: {e}") from e
    # A writer may have dropped the tags on the way.
    return _marked(out, sign)


def _marked(content: bytes, sign: str) -> bytes:
    """The medium with the value its sign stands for, where it carries none."""
    if carries_disclosure(content):
        return content
    value = DIGITAL_SOURCE_TYPE_MODIFIED if sign == MODIFIED else DIGITAL_SOURCE_TYPE_AI
    return watermark_media_bytes(content, "output_media", {"digital_source_type": value})


def signed_copy(content: bytes, name: str, language: Any, form: Any, *,
                generated: bool) -> Tuple[bytes, str]:
    """The copy that leaves the platform, and the name it goes out under.

    A medium that gets no sign (`sign_of`) comes back as it is. One that
    should carry it and could not be given it comes back with the marking in
    the file alone, and its name says `_ai_generated`: a download that fails
    is worse.
    """
    sign = sign_of(disclosed_source_type(content), generated=generated)
    if sign is None:
        return content, name
    try:
        out = signed(content, sign, language, form)
    except SignError as why:
        logger.warning("[AI-SIGN] %s goes out without its sign: %s", name, why)
        return _marked(content, sign), unmarked_filename(name)
    return out, plain_filename(name) if carries_disclosure(out) else unmarked_filename(name)


def signed_answer(file_path, mimetype: str, name: str, *, entity_type: str = "output",
                  attachment: bool = False):
    """The answer of a route that hands out a stored file, where the page
    asked for the signed copy (`?sign=<language>&form=chip|band`); None where it
    did not.

    `entity_type` is the name the run recorded the file under. Material a
    person brought in gets the sign only where the file itself says that an
    AI made it.
    """
    from flask import request, send_file

    language = request.args.get(SIGN_PARAM)
    if language is None:
        return None
    content = Path(file_path).read_bytes()
    out, name = signed_copy(content, name, language, request.args.get(FORM_PARAM),
                            generated=is_generated_medium(content, entity_type))
    answer = send_file(io.BytesIO(out), mimetype=mimetype, as_attachment=attachment,
                       download_name=name)
    answer.headers["Cache-Control"] = "no-store"
    return answer
