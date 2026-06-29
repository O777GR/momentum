from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Sequence
from ..core.types import CodeAnalyzer, AnalysisIssue, Severity


class Flake8Analyzer(CodeAnalyzer):
    """Обёртка над flake8. Парсит вывод в структурированные Issues."""
    FLAKE8_PATTERN = re.compile(
        r"^(?P<file>[^:]+):(?P<line>\d+):(?P<col>\d+): (?P<code>[A-Z]\d+) (?P<msg>.+)$"
    )

    async def analyze(self, files: Sequence[Path]) -> Sequence[AnalysisIssue]:
        """Запускает flake8 и маппит вывод в AnalysisIssue."""
        if not files:
            return []
            
        cmd = [
            "flake8",
            "--format='%(path)s:%(row)d:%(col)d: %(code)s %(text)s'",
            *[str(f) for f in files]
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await proc.communicate()
        
        issues: list[AnalysisIssue] = []
        for line in stdout.decode(errors="replace").splitlines():
            if not (match := self.FLAKE8_PATTERN.match(line)):
                continue
            d = match.groupdict()
            severity = Severity.ERROR if d["code"].startswith("E") else Severity.WARNING
            issues.append(AnalysisIssue(
                file=Path(d["file"]),
                line=int(d["line"]),
                code=d["code"],
                message=d["msg"],
                severity=severity,
            ))
        return issues