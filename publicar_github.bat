@echo off
title Publicar NT-Browser no GitHub
echo ======================================================================
echo           Publicar NT-Browser no GitHub (https://github.com/NataNpg)
echo ======================================================================
echo.
echo PASSO 1:
echo Entre no seu GitHub e crie um novo repositorio com o nome: NT-Browser
echo Link direto: https://github.com/new
echo (Deixe o repositorio publico e NAO marque para criar README automatico)
echo.
echo Quando tiver criado a pagina do repositorio no GitHub, pressione qualquer tecla...
pause >nul
echo.
echo PASSO 2:
echo Conectando e enviando os arquivos...
git init
git add .
git commit -m "Lancamento do NT-Browser v1.0.0: Navegador ultra-leve com bloqueador nativo de anuncios e pop-ups"
git branch -M main
git remote remove origin 2>nul
git remote add origin https://github.com/NataNpg/NT-Browser.git
git push -u origin main

echo.
echo ======================================================================
echo Se o envio concluiu com sucesso, seu projeto ja esta disponivel em:
echo https://github.com/NataNpg/NT-Browser
echo ======================================================================
pause
