from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class DoctorIssue:
    """Проблема, найденная при диагностике проекта."""
    category: str
    severity: str  # "error" | "warning" | "info"
    message: str
    fix_command: str | None = None


class ProjectDoctor:
    """Диагност проекта: ищет причины, почему он не запускается."""
    def __init__(self, project_dir: Path) -> None:
        self._root = project_dir.resolve()

    async def run(self) -> Sequence[DoctorIssue]:
        """Запускает все проверки."""
        issues: list[DoctorIssue] = []
        issues.extend(self._check_python_env())
        issues.extend(await self._check_dependencies_smart())
        issues.extend(self._check_entry_points())
        return sorted(issues, key=lambda x: {"error": 0, "warning": 1, "info": 2}[x.severity])

    def _check_python_env(self) -> list[DoctorIssue]:
        issues: list[DoctorIssue] = []
        major, minor = sys.version_info[:2]
        if major < 3 or (major == 3 and minor < 10):
            issues.append(DoctorIssue(
                "env", "error",
                f"Python {major}.{minor} устарел. Рекомендуется 3.10+.",
                None
            ))
        return issues

    def _find_target_venv(self) -> Path | None:
        """Ищет виртуальное окружение внутри целевого проекта."""
        for name in [".venv", "venv", "env"]:
            venv = self._root / name
            if (venv / "pyvenv.cfg").exists():
                return venv
        return None

    def _get_venv_python(self, venv_dir: Path) -> Path:
        """Возвращает путь к python.exe внутри venv (кроссплатформенно)."""
        if sys.platform == "win32":
            return venv_dir / "Scripts" / "python.exe"
        return venv_dir / "bin" / "python"

    async def _check_dependencies_smart(self) -> list[DoctorIssue]:
        """Умная проверка зависимостей: сравнивает requirements.txt с реальным venv проекта."""
        req_file = self._root / "requirements.txt"
        if not req_file.exists():
            return []

        # Парсим имена пакетов (игнорируем версии, флаги, git-ссылки)
        required = []
        for line in req_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith(("#", "-", "git+", "http")):
                pkg = line.split(">=")[0].split("==")[0].split("!=")[0].split("<")[0].split("[")[0].strip()
                if pkg:
                    required.append(pkg)

        if not required:
            return []

        target_venv = self._find_target_venv()
        venv_python = self._get_venv_python(target_venv) if target_venv else None

        # Получаем список установленных пакетов ЦЕЛЕВОГО окружения
        installed = set()
        if venv_python and venv_python.exists():
            try:
                proc = await asyncio.create_subprocess_exec(
                    str(venv_python), "-m", "pip", "list", "--format=json",
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
                )
                stdout, _ = await proc.communicate()
                if proc.returncode == 0:
                    installed = {p["name"].lower() for p in json.loads(stdout)}
            except Exception:
                pass

        missing = [p for p in required if p.lower() not in installed]
        if not missing:
            return []  # Всё установлено

        # Генерируем точную команду установки через python целевого venv
        if target_venv:
            fix = f'"{venv_python}" -m pip install -r "{req_file}"'
        else:
            # Если venv нет, предлагаем создать его в проекте и установить
            sep = "&" if sys.platform == "win32" else "&&"
            fix = f'python -m venv .venv {sep} "{self._get_venv_python(self._root / ".venv")}" -m pip install -r "{req_file}"'

        return [DoctorIssue(
            "deps", "warning",
            f"Отсутствует {len(missing)} пакет(ов) в окружении проекта (напр: {', '.join(missing[:3])}{'...' if len(missing) > 3 else ''}).",
            fix
        )]

    def _check_entry_points(self) -> list[DoctorIssue]:
        candidates = {"main.py", "app.py", "cli.py", "manage.py", "__main__.py"}
        found = candidates & {f.name for f in self._root.iterdir() if f.is_file()}
        if not found:
            return [DoctorIssue(
                "entry", "error",
                "Не найдена стандартная точка входа (main.py / app.py / __main__.py).",
                "Проверьте README.md для команды запуска."
            )]
        return []