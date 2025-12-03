from fastapi import APIRouter
from app.odds.oddsapi_client import OddsApiClient

router = APIRouter()
client = OddsApiClient()

@router.get('/odds')
def odds(sport_key: str = 'soccer'):
    try:
        data = client.get_odds(sport_key)
        return {'ok': True, 'count': len(data), 'sample': data[:1]}
    except Exception as e:
        return {'ok': False, 'error': str(e)}
