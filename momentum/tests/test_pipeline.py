import pytest
from pathlib import Path
from momentum.core.types import AnalysisIssue, Severity, CodeAnalyzer
from momentum.core.pipeline import AnalysisPipeline


class DummyAnalyzer(CodeAnalyzer):
    async def analyze(self, files):
        return [AnalysisIssue(Path("test.py"), line=10, severity=Severity.ERROR, message="fail")]


@pytest.mark.asyncio
async def test_pipeline_aggregation():
    pipeline = AnalysisPipeline([DummyAnalyzer()])
    report = await pipeline.run([Path("dummy.py")])
    assert len(report.issues) == 1
    assert report.blocked is True
    assert report.issues[0].severity == Severity.ERROR


@pytest.mark.asyncio
async def test_pipeline_empty_files():
    pipeline = AnalysisPipeline([DummyAnalyzer()])
    report = await pipeline.run([])
    assert not report.issues
    assert not report.blocked