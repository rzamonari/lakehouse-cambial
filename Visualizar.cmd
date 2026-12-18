@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost
) else if exist "%USERPROFILE%\.pyenv\pyenv-win\versions\3.12.10\python.exe" (
  "%USERPROFILE%\.pyenv\pyenv-win\versions\3.12.10\python.exe" -m streamlit run app.py --server.address localhost
) else (
  python -m streamlit run app.py --server.address localhost
)
if errorlevel 1 pause
