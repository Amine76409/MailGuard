@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem On cherche Python : d'abord Anaconda, sinon celui de Windows
set PY=python
if exist "%USERPROFILE%\anaconda3\python.exe" set PY="%USERPROFILE%\anaconda3\python.exe"
%PY% -c "import flask, sklearn, pandas, joblib" 2>nul || %PY% -m pip install -r requirements.txt
echo La premiere fois, le modele apprend : attends une a deux minutes.
%PY% app.py
pause
