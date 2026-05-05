from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api.predict import router as predict_router
from app.api.fetch import router as fetch_router
from app.api.matches import router as matches_router

app = FastAPI(title='Predicciones Tipster API')
app.include_router(predict_router, prefix='/predict')
app.include_router(fetch_router, prefix='/fetch')
app.include_router(matches_router, prefix='/matches')
app.mount('/static', StaticFiles(directory='app/static'), name='static')

app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])

@app.get('/')
def root():
    return {'status':'ok', 'msg':'Backend running (API-FOOTBALL version)'}

@app.get('/app')
def web_app():
    return FileResponse('app/static/index.html')
