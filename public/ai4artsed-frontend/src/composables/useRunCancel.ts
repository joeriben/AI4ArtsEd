/**
 * The stop of ONE run a surface starts from its trigger (UCD-771, 2026-12-14).
 *
 * The trigger in the bar is also the way out of the run it started
 * (components/FlowRunButton.vue, `cancellable`). What the press does is the
 * same on every surface, so it stands here once: the run is given an
 * `AbortSignal` when it starts, a press on the ring aborts it, and every call
 * of the run that was handed the signal ends with it. A stream that closes is
 * what the server reads as its reader leaving, and the routes that watch for
 * that end the run's work on the card as well
 * (devserver/my_app/services/generation_abort.py,
 * `ended_when_its_reader_leaves`); the browser's side ending alone would leave
 * the GPU computing for nobody.
 *
 * `stopping` is the moment between the press and the run's end. The trigger
 * shows it in place and takes no further press, so a double press neither
 * starts the run again nor makes the ring flicker. The surface clears it by
 * calling `settle` with the signal of the run that ended, in the `finally` of
 * that run; a run that settles after a newer one began clears nothing.
 *
 * Leaving the surface stops its run (`onBeforeUnmount`). A surface kept alive
 * in a `KeepAlive` is not unmounted when the visitor switches instruments, so
 * its run goes on there as before; only the surface that is really taken down
 * takes its run with it. A surface whose run must outlive it (a store-held
 * round) passes `{ stopOnUnmount: false }`.
 *
 * What a stopped run leaves on the surface stays the surface's decision: a
 * stop is not a failure and is never reported as one (`isAbortError` in
 * services/directRun.ts tells the two apart).
 */
import { onBeforeUnmount, ref, type Ref } from 'vue'

export interface RunCancel {
  /** The stop was pressed and the run has not ended yet. */
  stopping: Ref<boolean>
  /** A run starts: the signal every call of this run is to be handed. */
  begin: () => AbortSignal
  /** The press on the ring. False where there was nothing left to stop. */
  cancel: () => boolean
  /** The run that was handed `signal` has ended, however it ended. */
  settle: (signal: AbortSignal | undefined) => void
  /** The signal of the run that is out, if one is. */
  signal: () => AbortSignal | undefined
  /** Whether the run that was handed `signal` was stopped. */
  stopped: (signal: AbortSignal | undefined) => boolean
}

export function useRunCancel(opts: { stopOnUnmount?: boolean } = {}): RunCancel {
  const stopping = ref(false)
  let controller: AbortController | null = null

  function begin(): AbortSignal {
    // A run that is somehow still out is stopped before the next one takes
    // its place: two runs of one surface must not answer into one display.
    controller?.abort()
    controller = new AbortController()
    stopping.value = false
    return controller.signal
  }

  function cancel(): boolean {
    if (!controller || controller.signal.aborted) return false
    stopping.value = true
    controller.abort()
    return true
  }

  function settle(signal: AbortSignal | undefined): void {
    if (!signal || controller?.signal !== signal) return
    controller = null
    stopping.value = false
  }

  function stopped(signal: AbortSignal | undefined): boolean {
    return !!signal?.aborted
  }

  if (opts.stopOnUnmount !== false) {
    onBeforeUnmount(() => {
      controller?.abort()
    })
  }

  return {
    stopping,
    begin,
    cancel,
    settle,
    signal: () => controller?.signal,
    stopped,
  }
}
