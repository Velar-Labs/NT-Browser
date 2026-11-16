@echo off
title Compilando NT-Browser para Windows...
echo ========================================================
echo   Compilando NT-Browser (Criando arquivo .exe)
echo ========================================================
echo.

python -m pip install pyinstaller PyQt6 PyQt6-WebEngine

echo.
echo Gerando executavel standalone...
pyinstaller --noconfirm --onedir --windowed --add-data "newtab.html;." --name "NT-Browser" main.py

echo.
echo ========================================================
echo   Concluido com sucesso!
echo   O executavel esta na pasta: dist\NT-Browser\NT-Browser.exe
echo ========================================================
pause
