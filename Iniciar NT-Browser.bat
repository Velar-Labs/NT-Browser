@echo off
title Iniciando NT-Browser...
cd /d "%~dp0"
if exist "main.py" (
    start pythonw main.py
) else (
    start NT-Browser.exe
)
