"""A program that ends with the run it works for (UCD-965, 2026-12-28).

Two of the platform's synthesisers are programs of their own, run once per
utterance: `piper` and `espeak-ng`. `subprocess.run` waits for such a program
to its end, whatever happened to the run that started it. `run_unless_stopped`
is that call with one difference: a run that was stopped kills its program and
raises `RunStopped`.

The run is the one of the context (`generation_abort.CURRENT_RUN_ID`), which
`asyncio.to_thread` carries onto the thread this blocks. Outside a run nothing
is ever stopped, and what comes back is what `subprocess.run` returned.
"""
import subprocess
from typing import Sequence

from my_app.services.generation_abort import end_if_stopped

# How often a running program's run is asked after. The wait ends the moment
# the program does, so this costs an utterance nothing.
ASK_EVERY_S = 0.25


def run_unless_stopped(command: Sequence[str], given: bytes) -> subprocess.CompletedProcess:
    """Run `command` with `given` on its standard input, both outputs kept.

    There is no time limit: the program ends by itself, or its run is stopped.
    A run that is stopped already starts no program.
    """
    end_if_stopped()
    process = subprocess.Popen(command, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    unsent = given
    try:
        while True:
            try:
                out, err = process.communicate(input=unsent, timeout=ASK_EVERY_S)
                return subprocess.CompletedProcess(command, process.returncode, out, err)
            except subprocess.TimeoutExpired:
                # The input was handed over with the first call; `communicate`
                # keeps what it has not written yet and takes no second one.
                unsent = None
                end_if_stopped()
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
