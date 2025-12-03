from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.predict import router as predict_router
from app.api.fetch import router as fetch_router

app = FastAPI(title='PrediccionesTipsterOddsAPI')
app.include_router(predict_router, prefix='/predict')
app.include_router(fetch_router, prefix='/fetch')

app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])

@app.get('/')
def root():
    return {'status':'ok', 'msg':'Backend running (OddsAPI.com version)'}
