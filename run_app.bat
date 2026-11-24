@echo off
start "Astro API" powershell -NoExit -Command "Set-Location -LiteralPath '%~dp0backend'; & '.\venv\Scripts\python.exe' -m uvicorn main:app --reload --host 127.0.0.1 --port 8000"
start "Astro Frontend" powershell -NoExit -Command "Set-Location -LiteralPath '%~dp0frontend'; npm.cmd run dev -- --host 127.0.0.1"
