import os, requests

class OddsApiClient:
    """Simple adapter for OddsAPI.com (https://www.oddsapi.io or similar).
    This is a template — check the exact endpoints and parameters of your chosen provider.
    Set environment variable ODDSAPI_KEY with your key.
    """
    def __init__(self):
        self.key = os.environ.get('ODDSAPI_KEY','')
        if not self.key:
            # do not raise here; functions will raise when called
            pass
        # example base (replace if your provider differs)
        self.base = 'https://api.the-odds-api.com'  # placeholder, adjust to OddsAPI.com docs

    def get_odds(self, sport='soccer'):
        if not self.key:
            raise RuntimeError('ODDSAPI_KEY not set (export ODDSAPI_KEY)')
        # NOTE: Adjust the URL/params to your provider. This is a placeholder example.
        params = {'apiKey': self.key, 'sport': sport, 'region': 'eu', 'mkt': 'h2h'}
        r = requests.get(f"{self.base}/v4/sports/{sport}/odds", params=params, timeout=10)
        r.raise_for_status()
        return r.json()
