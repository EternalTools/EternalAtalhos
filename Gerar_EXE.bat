@echo off
setlocal
chcp 65001 >nul
title Gerar o EternalAtalhos.exe
cd /d "%~dp0"

rem  Uso:  Gerar_EXE.bat   -> pasta dist\EternalAtalhos com o EternalAtalhos.exe (nao precisa de Python para abrir)

for %%F in (EternalAtalhos.py EternalAtalhos_idioma.py EternalAtalhos_en.py EternalAtalhos.spec EternalAtalhos.ico icone.png requirements.txt) do if not exist "%%F" (
  echo.
  echo  Falta o arquivo: %%F
  echo  Missing file: %%F
  echo  Coloque todos os arquivos do EternalAtalhos na mesma pasta.
  echo  Put all EternalAtalhos files in the same folder.
  echo.
  pause
  exit /b 1
)

set "PY="
python -c "import sys" >nul 2>&1
if not errorlevel 1 set "PY=python"
if not defined PY (
  py -3 -c "import sys" >nul 2>&1
  if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
  echo.
  echo  Python 3 nao encontrado. Instale em python.org marcando "Add python.exe to PATH".
  echo  Python 3 not found. Install it from python.org with "Add python.exe to PATH" checked.
  echo.
  pause
  exit /b 1
)

echo.
echo  Instalando os componentes (so demora na primeira vez)...
echo  Installing the components, only slow the first time...
rem  So o PyInstaller e atualizado; o PySide6 fica na versao que ja funciona.
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 goto :erro
%PY% -m pip install -r requirements.txt
if errorlevel 1 goto :erro

echo.
echo  Gerando o programa (pode levar alguns minutos)...
echo  Building the program, this may take a few minutes...
%PY% -m PyInstaller EternalAtalhos.spec --noconfirm --clean
if errorlevel 1 goto :erro

echo.
echo  Conferindo o programa gerado...
echo  Checking the built program...
start "" /wait dist\EternalAtalhos\EternalAtalhos.exe --autoteste "%TEMP%\eternalatalhos_autoteste.txt"
type "%TEMP%\eternalatalhos_autoteste.txt"
echo.
echo  Pronto!  dist\EternalAtalhos\EternalAtalhos.exe
echo  Done!  dist\EternalAtalhos\EternalAtalhos.exe
echo  Se ja usava o "abrir junto com o Windows", abra o .exe uma vez: ele passa a ligar pelo .exe.
echo  If you already used "open with Windows", open the .exe once: it then starts from the .exe.
explorer dist\EternalAtalhos
echo.
pause
exit /b 0

:erro
echo.
echo  Deu erro. Copie o texto acima para pedir ajuda.
echo  Something went wrong. Copy the text above to ask for help.
echo.
pause
exit /b 1
