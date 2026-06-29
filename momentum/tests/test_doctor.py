import pytest
import sys
from pathlib import Path
from momentum.doctor.scanner import ProjectDoctor


@pytest.mark.asyncio
async def test_doctor_detects_missing_entry_point(tmp_path: Path):
    doc = ProjectDoctor(tmp_path)
    issues = await doc.run()
    assert any(i.category == "entry" and i.severity == "error" for i in issues)


@pytest.mark.asyncio
async def test_doctor_detects_requirements(tmp_path: Path):
    (tmp_path / "requirements.txt").touch()
    (tmp_path / "main.py").write_text("print('ok')")
    doc = ProjectDoctor(tmp_path)
    issues = await doc.run()
    assert any(i.category == "deps" and "requirements.txt" in i.message for i in issues)