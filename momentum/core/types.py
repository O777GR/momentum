from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Protocol, Sequence


class Severity(str, Enum):
    """Уровни критичности найденных проблем."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

    @property
    def blocks_push(self) -> bool:
        """Возвращает True для ERROR и CRITICAL."""
        return self in {Severity.ERROR, Severity.CRITICAL}


@dataclass(frozen=True)
class AnalysisIssue:
    """Единая модель найденной проблемы при анализе кода."""
    file: Path
    line: int | None = None
    code: str = ""
    message: str = ""
    severity: Severity = Severity.INFO


@dataclass(frozen=True)
class AnalysisReport:
    """Агрегированный отчёт пайплайна."""
    issues: list[AnalysisIssue] = field(default_factory=list)
    blocked: bool = False

    @property
    def summary(self) -> str:
        """Формирует краткую статистику по severity."""
        counts = {s: 0 for s in Severity}
        for issue in self.issues:
            counts[issue.severity] += 1
        return ", ".join(f"{v} {k}" for k, v in counts.items() if v > 0)


class CodeAnalyzer(Protocol):
    """Интерфейс для плагинов статического анализа."""
    async def analyze(self, files: Sequence[Path]) -> Sequence[AnalysisIssue]: ...