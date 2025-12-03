# Predicciones Tipster - Hybrid (OddsAPI.com version)

Contenido:
- backend/ : FastAPI backend (endpoints: /predict/prob, /fetch/odds)
- backend integrates with OddsAPI.com (adapter at backend/app/odds/oddsapi_client.py)
- tipster engine combining A (conservative), B (value), C (high-risk) and D (automatic triggers)
- scripts/ : backtesting and normalization helpers
- mobile_flutter/ : minimal Flutter app to request predictions (APK ready to build)

Important:
- Obtain an OddsAPI.com API key and set it as environment variable `ODDSAPI_KEY`.
- Do NOT commit API keys to GitHub. Use GitHub Secrets for CI.

Quick start summary:
1. Unzip the package.
2. Backend:
   - cd backend
   - python -m venv venv
   - source venv/bin/activate   (Windows: venv\Scripts\activate)
   - pip install -r requirements.txt
   - export ODDSAPI_KEY="your_key_here"
   - uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
3. Mobile:
   - Install Flutter
   - cd mobile_flutter
   - flutter pub get
   - flutter run (or flutter build apk)

If you want, I will guide you step-by-step to push this to your GitHub and build the APK.
