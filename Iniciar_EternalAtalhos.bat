@echo off
setlocal
chcp 65001 >nul
title EternalAtalhos
cd /d "%~dp0"

rem  Dois cliques liga o EternalAtalhos e abre a janela das associacoes.
rem  Ele fica perto do relogio (bandeja); esta janela preta fecha sozinha.

if not exist "EternalAtalhos.py" (
  echo.
  echo  Falta o arquivo: EternalAtalhos.py
  echo  Missing file: EternalAtalhos.py
  echo  %~dp0
  echo  Coloque todos os arquivos do EternalAtalhos na mesma pasta.
  echo  Put all EternalAtalhos files in the same folder.
  echo.
  pause
  exit /b 1
)

call :procurar
if defined PY goto :run

echo.
echo  Instalando o PySide6 (as janelas) - so na primeira vez...
echo  Installing PySide6, the windows library - first time only...
echo.
rem  Sem --upgrade: so instala o que falta e nunca troca a versao do PySide6 que ja funciona.
python -m pip install -r requirements.txt
if errorlevel 1 py -3 -m pip install -r requirements.txt
call :procurar
if defined PY goto :run

rem  O PySide6 esta instalado, mas nao abre (erro de DLL)?
python -m pip show PySide6 >nul 2>&1
if errorlevel 1 py -3 -m pip show PySide6 >nul 2>&1
if not errorlevel 1 (
  echo.
  echo  O PySide6 esta instalado, mas nao abre ^(erro de DLL^).
  echo  Rode o Consertar_PySide6.bat desta pasta e depois abra de novo.
  echo  PySide6 is installed but fails to load. Run Consertar_PySide6.bat and open this again.
  echo.
  pause
  exit /b 1
)

echo.
echo  Nao consegui instalar. Confira se o Python 3 esta instalado (python.org,
echo  marcando "Add python.exe to PATH") e rode este arquivo de novo.
echo  Could not install. Check that Python 3 is installed, from python.org with "Add python.exe to PATH" checked, and run this file again.
echo.
pause
exit /b 1

:run
rem  pythonw liga sem deixar esta janela preta aberta (o EternalAtalhos fica perto do relogio)
if "%PY%"=="python" (
  where pythonw >nul 2>&1 && (start "" pythonw EternalAtalhos.py %* & exit /b 0)
)
if "%PY%"=="py -3" (
  where pyw >nul 2>&1 && (start "" pyw -3 EternalAtalhos.py %* & exit /b 0)
)
%PY% EternalAtalhos.py %*
if errorlevel 1 pause
exit /b

:procurar
set "PY="
python -c "from PySide6 import QtCore, QtWidgets, QtNetwork" >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY exit /b 0
py -3 -c "from PySide6 import QtCore, QtWidgets, QtNetwork" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
exit /b 0
