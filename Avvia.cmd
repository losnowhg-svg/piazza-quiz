@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto errore
)
if not exist ".venv\pronto" (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto errore
  echo ok>.venv\pronto
)
if not exist ".streamlit\secrets.toml" (
  .venv\Scripts\python.exe -c "import secrets,pathlib; pathlib.Path('.streamlit').mkdir(exist_ok=True); pathlib.Path('.streamlit/secrets.toml').write_text('REGIA_PASSWORD = '+repr(secrets.token_urlsafe(15)))" || goto errore
)
echo La password della regia e' nel file .streamlit\secrets.toml
echo Per i telefoni usa il Network URL sulla stessa rete Wi-Fi.
.venv\Scripts\python.exe -m streamlit run app.py
pause
exit /b
:errore
echo Verifica di avere Python 3.12 con il launcher py e una connessione Internet.
pause
