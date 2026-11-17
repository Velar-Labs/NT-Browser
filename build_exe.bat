@echo off
title Compilando NT-Browser para Windows...
echo ========================================================
echo   Compilando NT-Browser (Criando arquivo .exe)
echo ========================================================
echo.

python -m pip install PyQt6 pywebview pythonnet pyinstaller

echo.
echo Gerando executavel standalone ultra-otimizado...
pyinstaller --noconfirm NT-Browser.spec

echo.
echo Copiando dependencias essenciais...
if exist "dist\NT-Browser\_internal\PyQt6\" (
    for /f "delims=" %%i in ('python -c "import PyQt6.sip; print(PyQt6.sip.__file__)" 2^>nul') do (
        copy /y "%%i" "dist\NT-Browser\_internal\PyQt6\" >nul 2>&1
    )
)

if not exist "dist\NT-Browser\wv2_lib" (
    xcopy /e /i /y "wv2_lib" "dist\NT-Browser\wv2_lib" >nul 2>&1
)

xcopy /e /i /y "material_you_newtab" "dist\NT-Browser\material_you_newtab" >nul 2>&1

copy /y "newtab.html" "dist\NT-Browser\" >nul 2>&1
copy /y "logo.png" "dist\NT-Browser\" >nul 2>&1
copy /y "logo_256.png" "dist\NT-Browser\" >nul 2>&1
copy /y "logo.ico" "dist\NT-Browser\" >nul 2>&1
if exist "bookmarks.json" copy /y "bookmarks.json" "dist\NT-Browser\" >nul 2>&1

echo.
echo ========================================================
echo   Concluido com sucesso!
echo   O executavel esta em: dist\NT-Browser\NT-Browser.exe
echo ========================================================
pause
