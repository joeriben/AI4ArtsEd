"""
The rules a new password meets (my_app/lab/password_policy.py), those of NIST
SP 800-63B-4, 3.1.1.2, and the form in which a password is hashed and
verified (lab/auth_service.py).

The list of breached passwords is the suite's own small file
(tests/fixtures/password_blocklist.txt, set in conftest.py); a test that needs
another one points the variable at a file of its own.

Run: python3 -m pytest devserver/tests/test_password_policy.py -q
"""
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from werkzeug.security import generate_password_hash

from my_app.lab import password_policy as P
from my_app.lab.auth_service import hash_password, verify_password


def _code(password, context=()):
    refused = P.refusal(password, context)
    return refused.code if refused is not None else None


# ---------------------------------------------------------------------------
# Length
# ---------------------------------------------------------------------------
def test_fifteen_characters_are_the_least():
    sample = "x7Gq2mLp9wRt4vZ"
    assert len(sample) == 15
    assert _code(sample[:14]) == "too_short"
    assert _code(sample) is None


def test_a_character_is_counted_after_nfc():
    """Eight accented letters typed in decomposed form are sixteen code
    points and eight characters."""
    decomposed = unicodedata.normalize("NFD", "éàüöäéàü")
    assert len(decomposed) == 16
    refused = P.refusal(decomposed)
    assert refused.code == "too_short" and refused.length == 8


def test_at_most_the_maximum():
    longest = "".join(chr(0x61 + (i * 7) % 26) for i in range(P.MAX_LENGTH))
    assert _code(longest) is None
    refused = P.refusal(longest + "q")
    assert refused.code == "too_long" and refused.length == P.MAX_LENGTH + 1


def test_every_character_is_accepted_and_no_mix_is_asked():
    assert _code("only lowercase letters here") is None
    assert _code("пароль из кириллицы") is None
    assert _code("🙂🙃 emoji and words 🙂") is None


def test_a_refusal_names_its_reason_and_the_bounds():
    assert P.refusal("short").as_answer() == {
        "error": "password_refused", "reason": "too_short", "length": 5,
        "minimum": P.MIN_LENGTH, "maximum": P.MAX_LENGTH,
    }


# ---------------------------------------------------------------------------
# The blocklist: repetition, context, breaches
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("password", ["a" * 15, "ab" * 8, "abc" * 5, "abcd" * 4, " " * 15])
def test_a_repeated_character_or_group_is_refused(password):
    assert _code(password) == "repetitive"


def test_the_words_of_the_context_are_refused_with_digits_or_signs_appended():
    context = P.context_of("johanna.mustermann@example.org", None, "Johanna Mustermann")
    assert _code("johanna.mustermann@example.org", context) == "context"
    assert _code("JohannaMustermann2026", context) == "context"
    assert _code("Johanna Mustermann!!", context) == "context"
    # The whole password is compared, never a part of it.
    assert _code("Mustermann Johanna 2026", context) is None


def test_the_user_name_is_a_word_of_the_context():
    context = P.context_of(None, "kursleitung-erlangen", None)
    assert _code("Kursleitung-Erlangen-1", context) == "context"


def test_the_names_of_the_platform_are_words_of_every_context():
    assert _code("ai4artsed-2026!!!") == "context"
    assert _code("Atelier123456789") == "context"


def test_a_context_word_of_fewer_than_four_letters_is_not_compared():
    assert _code("Al1234567890123", ("Al",)) is None


def test_the_whole_password_is_compared_with_the_list_in_any_case():
    assert _code("correcthorsebatterystaple") == "blocklisted"
    assert _code("CorrectHorseBatteryStaple") == "blocklisted"
    assert _code("correcthorsebatterystaple and more") is None


def test_the_list_is_read_again_when_it_changes(tmp_path, monkeypatch):
    listed = tmp_path / "list.txt"
    listed.write_text("first-entry-of-the-list\n", encoding="utf-8")
    monkeypatch.setenv(P.BLOCKLIST_ENV, str(listed))
    assert _code("second-entry-of-the-list") is None
    listed.write_text("first-entry-of-the-list\nsecond-entry-of-the-list\n", encoding="utf-8")
    assert _code("second-entry-of-the-list") == "blocklisted"


def test_without_the_list_no_password_is_set(tmp_path, monkeypatch):
    monkeypatch.setenv(P.BLOCKLIST_ENV, str(tmp_path / "missing.txt"))
    with pytest.raises(P.BlocklistUnavailable):
        P.refusal("x7Gq2mLp9wRt4vZ")
    assert "missing.txt" in P.blocklist_problem()
    # A password refused for its length needs no list.
    assert _code("short") == "too_short"

    empty = tmp_path / "empty.txt"
    empty.write_text("\n", encoding="utf-8")
    monkeypatch.setenv(P.BLOCKLIST_ENV, str(empty))
    with pytest.raises(P.BlocklistUnavailable):
        P.refusal("x7Gq2mLp9wRt4vZ")


# ---------------------------------------------------------------------------
# Hashing and verifying
# ---------------------------------------------------------------------------
def test_a_password_verifies_in_either_unicode_form():
    composed = "Grüße aus Erlangen"
    decomposed = unicodedata.normalize("NFD", composed)
    assert composed != decomposed
    stored = hash_password(decomposed)
    assert verify_password(stored, composed)
    assert verify_password(stored, decomposed)
    assert not verify_password(stored, "Gruesse aus Erlangen")


def test_a_password_hashed_as_typed_before_still_verifies():
    """Before 2026-11-20 a password was hashed as it was typed."""
    decomposed = unicodedata.normalize("NFD", "Grüße aus Erlangen")
    stored = generate_password_hash(decomposed, method="pbkdf2:sha256")
    assert verify_password(stored, decomposed)
