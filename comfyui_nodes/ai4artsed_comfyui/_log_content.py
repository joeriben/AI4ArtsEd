"""What a log line of the platform's nodes may carry of a participant's text.

ComfyUI runs as a process of its own and cannot read the DevServer's setting
for research data retention (RESEARCH_DATA_RETENTION, devserver/my_app/
services/research_retention.py), and the journal it writes to is kept longer
than 24 hours. So a prompt, a generated text or anything else written from a
participant's text goes into the log here as its kind and length only, in the
form research_retention.loggable writes while '24h' is in force:
`<kind, N chars>`.

Stdlib only.
"""


def _content_free(text, kind="text"):
    """`<kind, N chars>` in place of `text`."""
    if text is None:
        return "None"
    if not isinstance(text, str):
        text = str(text)
    return f"<{kind}, {len(text)} chars>"
