import random
from app.odds.oddsapi_client import OddsApiClient
from app.utils.normalize_odds import remove_vig_shin

class TipsterEngine:
    def __init__(self):
        self.conservative_ev_threshold = 0.05
        self.value_ev_threshold = 0.02
        self.highrisk_ev_threshold = 0.1
        self.min_odds_conservative = 1.25
        self.max_odds_conservative = 2.1

    def _extract_best_from_event(self, event):
        # event format depends on provider; this is a best-effort extractor
        best = {'home':None,'draw':None,'away':None}
        for book in event.get('bookmakers', []):
            for market in book.get('markets', []):
                if market.get('key') != 'h2h': continue
                for outcome in market.get('outcomes', []):
                    name = outcome.get('name','').lower()
                    price = outcome.get('price') or outcome.get('odds')
                    if 'home' in name or name in ['1','team1']:
                        if best['home'] is None or price>best['home']: best['home']=price
                    if 'draw' in name or name in ['x']:
                        if best['draw'] is None or price>best['draw']: best['draw']=price
                    if 'away' in name or name in ['2','team2']:
                        if best['away'] is None or price>best['away']: best['away']=price
        return best

    def _compute_ev(self, model_prob, odds):
        return (model_prob * (odds - 1)) - (1 - model_prob)

    def predict_match(self, home_id, away_id, league_id, date):
        client = OddsApiClient()
        try:
            events = client.get_odds('soccer')
        except Exception:
            events = []
        event = events[0] if events else None

        # Simple model placeholder - replace with trained model later
        p_home = random.uniform(0.38, 0.62)
        p_draw = random.uniform(0.10, 0.28)
        p_away = max(0.0, 1.0 - p_home - p_draw)
        model_probs = {'home': round(p_home,3), 'draw': round(p_draw,3), 'away': round(p_away,3)}

        best = {'home':None,'draw':None,'away':None}
        if event:
            best = self._extract_best_from_event(event)
            odds_list = [o for o in (best['home'], best['draw'], best['away']) if o]
            try:
                no_vig = remove_vig_shin(odds_list) if len(odds_list)>0 else None
            except Exception:
                no_vig = None
        picks = []

        # Conservative (A)
        for side in ['home','draw','away']:
            o = best.get(side)
            mp = model_probs.get(side)
            if o and mp:
                ev = self._compute_ev(mp, o)
                if (o >= self.min_odds_conservative and o <= self.max_odds_conservative and ev >= self.conservative_ev_threshold):
                    picks.append({'type':'conservative','side':side,'odds':o,'model_prob':mp,'ev':round(ev,3)})

        # Value (B)
        for side in ['home','draw','away']:
            o = best.get(side)
            mp = model_probs.get(side)
            if o and mp:
                ev = self._compute_ev(mp, o)
                if ev >= self.value_ev_threshold and o >= 1.5:
                    picks.append({'type':'value','side':side,'odds':o,'model_prob':mp,'ev':round(ev,3)})

        # High-risk (C) - higher odds range and higher ev threshold
        for side in ['home','draw','away']:
            o = best.get(side)
            mp = model_probs.get(side)
            if o and mp:
                ev = self._compute_ev(mp, o)
                if o >= 2.5 and ev >= self.highrisk_ev_threshold:
                    picks.append({'type':'highrisk','side':side,'odds':o,'model_prob':mp,'ev':round(ev,3)})

        # Automatic triggers (D) - combine event conditions (placeholder logic)
        # Example: if model strongly favors team and odds moved in favorable direction -> automatic pick
        auto_triggers = []
        if event and 'bookmakers' in event:
            # placeholder: detect rapid line movement or late value (requires historical odds)
            auto_triggers.append({'reason':'auto_example','action':'consider'})

        picks_sorted = sorted(picks, key=lambda x: (0 if x['type']=='conservative' else (1 if x['type']=='value' else 2), -x['ev']))
        return {'model_probs': model_probs, 'market_best': best, 'picks': picks_sorted, 'auto_triggers': auto_triggers}
