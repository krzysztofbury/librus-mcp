"""One limit that tells a hung process from a slow one."""

import anyio

# Why: at 12 runnable processes per core one healthy test took 180 s (#234); a hang never ends.
HANG_SECONDS = 300
# Why: the named TimeoutError must come before pytest-timeout, which kills the worker on Windows.
TEST_TIMEOUT_SECONDS = HANG_SECONDS + 60


def fail_if_hung():
    return anyio.fail_after(HANG_SECONDS)
