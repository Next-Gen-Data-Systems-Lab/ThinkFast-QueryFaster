import asyncio
import contextlib
import os
import shutil
import signal
import sys
from pathlib import Path

SECONDS = 60
MAX_BYTES = 100_000
BWRAP = shutil.which("bwrap")


def sandbox(articles: Path, work: Path | None) -> list[str]:
    """No network, no view of other processes, and nothing of the project but the articles
    and the work folder. /proc is empty: these nodes refuse to mount a new one."""
    binds = ["--ro-bind", sys.prefix, sys.prefix, "--ro-bind", articles, articles]
    if work:
        binds += ["--bind", work, work]
    return [
        *(BWRAP, "--ro-bind", "/", "/", "--dev", "/dev", "--tmpfs", "/proc"),
        *("--tmpfs", "/tmp", "--tmpfs", Path.cwd(), *binds),
        *("--unshare-net", "--unshare-pid", "--die-with-parent", "--chdir", articles),
    ]


async def run(command: str, articles: Path, work: Path | None = None) -> str:
    env = {"PATH": os.environ["PATH"], "HOME": "/tmp"}
    if work:
        env["WORK"] = str(work)
    process = await asyncio.create_subprocess_exec(
        *(sandbox(articles, work) if BWRAP else ()),
        "bash",
        "-c",
        command,
        cwd=articles,
        env=env,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        output = await asyncio.wait_for(_read(process.stdout), SECONDS)
        note = "" if len(output) <= MAX_BYTES else "\n[output cut]"
    except TimeoutError:
        output, note = b"", f"[stopped after {SECONDS} seconds]"
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGKILL)
    await process.wait()
    return output[:MAX_BYTES].decode(errors="replace") + note


async def _read(stream: asyncio.StreamReader) -> bytes:
    chunks, size = [], 0
    while size <= MAX_BYTES and (chunk := await stream.read(65536)):
        chunks.append(chunk)
        size += len(chunk)
    return b"".join(chunks)
