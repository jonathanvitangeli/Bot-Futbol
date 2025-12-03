import pandas as pd
def simulate(csv_path, stake=1.0, threshold_ev=0.02):
    df = pd.read_csv(csv_path, parse_dates=['date'])
    bankroll=0.0; bets=0; wins=0
    for _,r in df.iterrows():
        p = r.get('model_prob_home', None)
        o = r.get('home_odds', None)
        if pd.isna(o) or p is None: continue
        ev = (p*(o-1)) - (1-p)
        if ev>threshold_ev:
            bets+=1
            if r['result']=='home': bankroll += stake*(o-1); wins+=1
            else: bankroll -= stake
    roi = bankroll / (bets*stake) if bets>0 else 0.0
    return {'bankroll':bankroll,'bets':bets,'wins':wins,'roi':roi}
