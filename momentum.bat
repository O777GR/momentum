@echo off
setlocal EnableDelayedExpansion

REM === Настройки ===
set PROJECT_ROOT=D:\Momentum
set VENV_PYTHON=D:\Momentum\.venv\Scripts\python.exe

REM === Проверка наличия ключевых файлов ===
if not exist "%PROJECT_ROOT%\momentum\cli.py" (
    echo ❌ Файл momentum\cli.py не найден!
    echo Проверь структуру папок.
    exit /b 1
)

REM === Добавляем проект в PYTHONPATH ДО запуска Python ===
set PYTHONPATH=%PROJECT_ROOT%

REM === Запускаем Python напрямую, без activate (надёжнее на Windows) ===
"%VENV_PYTHON%" -m momentum.cli %*

endlocal