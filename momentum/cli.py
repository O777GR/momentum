from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Annotated
import typer
from .core.git import get_changed_files
from .core.pipeline import AnalysisPipeline
from .core.types import Severity
from .analyzers.flake8_wrapper import Flake8Analyzer
from .doctor.scanner import ProjectDoctor

app = typer.Typer(
    help="Momentum — умный аудит кода при git push и диагностика проектов",
    add_completion=False,
    rich_markup_mode="rich",
)


@app.command()
def audit(
    cwd: Annotated[Path | None, typer.Option("--cwd", exists=True, file_okay=False)] = None,
    from_ref: Annotated[str, typer.Option("--from")] = "HEAD",
    to_ref: Annotated[str, typer.Option("--to")] = "HEAD",
    json_output: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Запуск анализа изменённых файлов перед push."""
    try:
        changed = asyncio.run(get_changed_files(from_ref, to_ref, cwd=cwd))
        if not changed:
            typer.echo("✅ Нет изменённых Python-файлов. Аудит пропущен.")
            return

        pipeline = AnalysisPipeline([Flake8Analyzer()])
        report = asyncio.run(pipeline.run(changed))

        if json_output:
            typer.echo(json.dumps([
                {"file": str(i.file), "line": i.line, "code": i.code, "severity": i.severity.value, "message": i.message}
                for i in report.issues
            ], indent=2, ensure_ascii=False))
        else:
            for issue in report.issues:
                match issue.severity:
                    case Severity.CRITICAL: prefix = "🔴 CRIT"
                    case Severity.ERROR:    prefix = "🚨 ERROR"
                    case Severity.WARNING:  prefix = "⚠️  WARN"
                    case _:                 prefix = "ℹ️  INFO"
                typer.echo(f"{prefix} {issue.file}:{issue.line or '?'} [{issue.code}] {issue.message}")

            typer.echo(f"\n📊 Отчёт: {report.summary}")
            if report.blocked:
                typer.echo("🚫 Push заблокирован Momentum. Исправьте критические ошибки.", err=True)
                sys.exit(1)
            typer.echo("✅ Momentum: Все проверки пройдены.")
    except Exception as e:
        typer.echo(f"❌ Ошибка аудита: {e}", err=True)
        sys.exit(2)


@app.command()
def doctor(
    project_dir: Annotated[Path, typer.Argument(exists=True, file_okay=False)],
) -> None:
    """Диагностика стороннего проекта: почему он не запускается."""
    try:
        doc = ProjectDoctor(project_dir)
        report = asyncio.run(doc.run())
        if not report:
            typer.echo("✅ Проект выглядит готовым к запуску.")
            return

        typer.echo(f"🔍 Найдено проблем: {len(report)}\n")
        for issue in report:
            icon = {"error": "🔴", "warning": "⚠️", "info": "ℹ️"}.get(issue.severity, "❓")
            typer.echo(f"{icon} [{issue.category.upper()}] {issue.message}")
            if issue.fix_command:
                # Исправлено: typer.echo не принимает fg, используем typer.secho
                typer.secho(f"   💡 Исправить: `{issue.fix_command}`", fg="blue")
            typer.echo()
    except Exception as e:
        typer.echo(f"❌ Ошибка диагностики: {e}", err=True)
        sys.exit(2)

if __name__ == "__main__":
    app()