@echo off
title Compilando NT-Browser para Windows...
echo ========================================================
echo   Compilando NT-Browser (Criando arquivo .exe)
echo ========================================================
echo.

python -m pip install PyQt6 PyQt6-WebEngine pyinstaller

echo.
echo Gerando executavel standalone...
pyinstaller --noconfirm NT-Browser.spec

echo.
echo Verificando dependencias...
if exist "dist\NT-Browser\_internal\PyQt6\" (
    for /f "delims=" %%i in ('python -c "import PyQt6.sip; print(PyQt6.sip.__file__)" 2^>nul') do (
        copy /y "%%i" "dist\NT-Browser\_internal\PyQt6\" >nul 2>&1
    )
)

echo.
echo ========================================================
echo   Concluido com sucesso!
echo   O executavel esta em: dist\NT-Browser\NT-Browser.exe
echo ========================================================
pause
