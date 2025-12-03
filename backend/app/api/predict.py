from fastapi import APIRouter
from pydantic import BaseModel
from app.services.tipster_engine import TipsterEngine

router = APIRouter()
engine = TipsterEngine()

class Query(BaseModel):
    home_team_id: int
    away_team_id: int
    league_id: int
    date: str

@router.post('/prob')
def prob(q: Query):
    return engine.predict_match(q.home_team_id, q.away_team_id, q.league_id, q.date)
