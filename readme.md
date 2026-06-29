# 🚀 Momentum

> Умный аудит кода при `git push` и интеллектуальная диагностика сторонних Python-проектов

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Style: PEP 8](https://img.shields.io/badge/Code%20Style-PEP%208-brightgreen.svg)](https://peps.python.org/pep-0008/)

Momentum — это CLI-утилита, которая работает как **автоматический ревьюер кода**. Он блокирует отправку изменений при критических ошибках, а также помогает быстро понять, почему сторонний проект не запускается на вашей машине.

## ✨ Ключевые возможности

| Режим | Описание |
|-------|----------|
| 🔍 **`audit`** | Анализирует **только изменённые** файлы перед `git push`. Параллельно запускает плагины (flake8, безопасность, стиль). Блокирует пуш при `ERROR/CRITICAL`. |
| 🩺 **`doctor`** | Диагностический режим для сторонних репозиториев. Умно проверяет окружение, зависимости и точки входа. **Не загрязняет ваш venv** — работает в контексте целевого проекта. |
| 🤖 **Gitea/CI** | Готов к интеграции в Git Hooks, GitHub Actions, Gitea Workflows и Commit Status API. |
| 🔌 **Плагины** | Архитектура на `Protocol`. Добавить свой анализатор = реализовать 1 метод `async def analyze()`. |

## 🏗 Архитектура

```
CLI (typer)
   ↓
GitDiffExtractor (async subprocess)
   ↓
AnalysisPipeline (asyncio.gather)
   ↓
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Flake8      │ │ Security    │ │ Custom...   │
└─────────────┘ └─────────────┘ └─────────────┘
   ↓
ReportGenerator → JSON / CLI вывод / Exit Code 1
```

- **Конкурентность**: `asyncio` для I/O-bound проверок, GIL не блокирует subprocess.
- **Безопасность**: `asyncio.create_subprocess_exec` (без `shell=True`), валидация путей, изоляция `doctor` от текущего окружения.
- **Сложность**: `O(n)` по файлам, `O(1)` по памяти относительно репозитория.

## 📦 Установка

```bash
# 1. Клонирование
git clone https://github.com/YOUR_USERNAME/Momentum.git
cd Momentum

# 2. Виртуальное окружение
python -m venv .venv

# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 3. Зависимости
pip install -r requirements.txt
```

## 🛠 Использование

### 🔍 Аудит кода
Проверяет изменения между коммитами:
```bash
python -m momentum.cli audit --from HEAD~1 --to HEAD
python -m momentum.cli audit --cwd /путь/к/проекту --from main --to feature-branch
```

### 🩺 Диагностика проекта
Почему сторонний репозиторий не запускается?
```bash
python -m momentum.cli doctor /путь/к/чужому/проекту
```
Умный поиск `venv`, сравнение `requirements.txt` с установленными пакетами, проверка точек входа.

### 🖥️ Удобный запуск (Windows)
Для быстрого доступа используйте `momentum.bat` в корне проекта:
```cmd
momentum.bat audit --cwd D:\MyProject
momentum.bat doctor D:\OtherProject
```

## 🔌 Интеграция с Git Hooks

### Pre-push hook (локальная блокировка)
Создайте файл `.git/hooks/pre-push` и сделайте его исполняемым:
```bash
#!/usr/bin/env bash
set -euo pipefail

while read local_ref local_sha remote_ref remote_sha; do :; done

python -m momentum.cli audit --from "$remote_sha" --to "$local_sha" --cwd "$(git rev-parse --show-toplevel)"
```
```bash
chmod +x .git/hooks/pre-push
```

### CI/CD (GitHub Actions / Gitea Workflows)
Пример шага для `yaml`:
```yaml
- name: Run Momentum Audit
  run: |
    pip install -r requirements.txt
    python -m momentum.cli audit --from ${{ github.event.before }} --to ${{ github.sha }}
```

## 📁 Структура проекта
```
momentum/
├── __init__.py
├── cli.py                # Точка входа (typer)
├── core/                 # Ядро
│   ├── types.py          # Контракты (Issue, Report, Protocol)
│   ├── git.py            # Async git-wrapper
│   └── pipeline.py       # Параллельный запуск анализаторов
├── analyzers/            # Плагины проверок
│   └── flake8_wrapper.py
└── doctor/               # Диагностика сторонних проектов
    └── scanner.py        # Smart env/dep checker
tests/                    # pytest-тесты
requirements.txt
momentum.bat              # Windows-обёртка для удобства
.gitignore
```

## 🔌 Как добавить свой анализатор

1. Создайте класс, реализующий `CodeAnalyzer`:
```python
from momentum.core.types import CodeAnalyzer, AnalysisIssue, Severity

class MyAnalyzer(CodeAnalyzer):
    async def analyze(self, files):
        issues = []
        for f in files:
            # ваша логика проверки
            issues.append(AnalysisIssue(file=f, severity=Severity.WARNING, message="Custom rule"))
        return issues
```
2. Подключите в `cli.py`:
```python
pipeline = AnalysisPipeline([Flake8Analyzer(), MyAnalyzer()])
```
Пайплайн автоматически запустит его параллельно и агрегирует результат.

## 📜 Лицензия
MIT © [Ваше Имя]

---
💡 **Совет**: Momentum создан для команд и одиночных разработчиков, которые ценят стабильность. Не даёт «сломанному» коду попасть в ветку, а `doctor` экономит часы на отладке окружения.