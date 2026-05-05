# Predicciones Tipster - Hybrid (API-FOOTBALL version)

Contenido:
- backend/ : FastAPI backend (endpoints: /matches/today, /matches/{fixture_id}/probabilities, /predict/prob, /fetch/odds)
- /matches/today is filtered by default to Argentina Primera División and UEFA Champions League.
- backend integrates with API-FOOTBALL (adapter at backend/app/football/api_football_client.py)
- tipster engine combining A (conservative), B (value), C (high-risk) and D (automatic triggers)
- scripts/ : backtesting and normalization helpers
- mobile_flutter/ : minimal Flutter app to request predictions (APK ready to build)

Important:
- Obtain an API-FOOTBALL key from API-Sports and set it as environment variable `API_FOOTBALL_KEY`.
- The old OddsAPI adapter is still present for compatibility and still uses `ODDSAPI_KEY`.
- Do NOT commit API keys to GitHub. Use GitHub Secrets for CI.

Quick start summary:
1. Unzip the package.
2. Backend:
   - cd backend
   - python -m venv venv
   - source venv/bin/activate   (Windows: venv\Scripts\activate)
   - pip install -r requirements.txt
   - export API_FOOTBALL_KEY="your_key_here"
   - uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
3. Mobile:
   - Install Flutter
   - cd mobile_flutter
   - flutter pub get
   - flutter run (or flutter build apk)

If you want, I will guide you step-by-step to push this to your GitHub and build the APK.
# Bot-Futbol
