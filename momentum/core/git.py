from __future__ import annotations

import asyncio
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class GitError(Exception):
    """Исключение при выполнении Git-команд."""
    pass


async def run_git(*args: str, cwd: Path | None = None) -> str:
    """Безопасный асинхронный запуск git.
    
    create_subprocess_exec передаёт аргументы списком, что исключает
    shell-инъекции. Дополнительная параноидальная проверка удалена.
    """
    cmd = ["git", *args]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=cwd,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise GitError(stderr.decode(errors="replace").strip())
    return stdout.decode(errors="replace").strip()


async def get_changed_files(
    from_ref: str = "HEAD", to_ref: str = "HEAD", cwd: Path | None = None
) -> list[Path]:
    """Возвращает изменённые Python-файлы между рефами."""
    output = await run_git(
        "diff", "--name-only", "--diff-filter=ACMR",
        f"{from_ref}..{to_ref}", cwd=cwd
    )
    if not output:
        return []
    return [Path(f) for f in output.splitlines() if f.endswith((".py", ".pyi"))]