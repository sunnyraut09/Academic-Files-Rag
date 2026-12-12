import time
from contextlib import contextmanager


@contextmanager
def timed(scope, stage, timings=None):
    """
    Time one stage and print a clearly labelled log line.

    Usage:
        with timed("ingest", "chunking", timings) as info:
            chunks = split_documents(documents)
            info["chunks"] = len(chunks)

    Log format:
        [PROFILE][ingest] chunking: 0.12s chunks=42
        [PROFILE][query] llm_generation: 1.80s FAILED(ServerError)

    - `info` is an optional dict for extra facts (counts, sizes) that are
      printed after the time. These are values the code already has, so
      measuring never causes extra processing or API calls.
    - If the stage raises, the time is still logged and marked FAILED, and
      the exception is re-raised unchanged. A FAILED time is the time until
      the failure, NOT a successful latency.
    - If a `timings` dict is passed, the seconds are stored in it under
      `stage` so the caller can print a summary.
    """
    info = {}
    failure = None
    start = time.perf_counter()

    try:
        yield info
    except Exception as error:
        failure = type(error).__name__
        raise
    finally:
        elapsed = time.perf_counter() - start

        if timings is not None:
            timings[stage] = elapsed

        details = " ".join(f"{key}={value}" for key, value in info.items())
        status = f"FAILED({failure})" if failure else ""
        extras = " ".join(part for part in (status, details) if part)

        print(f"[PROFILE][{scope}] {stage}: {elapsed:.2f}s {extras}".rstrip())


def log_summary(scope, timings, status="ok"):
    """Print one line with every recorded stage, plus their sum."""
    parts = " | ".join(f"{stage}={seconds:.2f}s" for stage, seconds in timings.items())
    total = sum(timings.values())
    print(f"[PROFILE][{scope}] SUMMARY status={status} :: {parts} | stages_sum={total:.2f}s")