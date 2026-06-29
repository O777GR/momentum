from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Sequence
from .types import CodeAnalyzer, AnalysisIssue, AnalysisReport

logger = logging.getLogger(__name__)


class AnalysisPipeline:
    """Координирует запуск анализаторов и агрегирует результаты.
    
    Args:
        analyzers: Последовательность объектов, реализующих CodeAnalyzer.
    """
    def __init__(self, analyzers: Sequence[CodeAnalyzer]) -> None:
        self._analyzers = analyzers

    async def run(self, files: Sequence[Path]) -> AnalysisReport:
        """Запускает анализ параллельно через asyncio.gather.
        
        Args:
            files: Список путей к файлам для проверки.
            
        Returns:
            AnalysisReport с найденными проблемами и флагом блокировки.
        """
        if not files:
            return AnalysisReport()
            
        logger.info("Starting analysis for %d files", len(files))
        tasks = [analyzer.analyze(files) for analyzer in self._analyzers]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        issues: list[AnalysisIssue] = []
        for res in results:
            if isinstance(res, Exception):
                logger.error("Analyzer failed: %s", res, exc_info=False)
                continue
            issues.extend(res)
            
        # Детерминированная сортировка по severity
        issues.sort(key=lambda x: x.severity.value)
        return AnalysisReport(
            issues=issues,
            blocked=any(i.severity.blocks_push for i in issues)
        )