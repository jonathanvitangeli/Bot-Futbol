import numpy as np

def decimal_to_implied(odds):
    odds = np.array(odds, dtype=float)
    return 1.0 / odds

def remove_vig_proportional(odds):
    implied = decimal_to_implied(odds)
    s = implied.sum()
    if s <= 0:
        return (np.ones(len(odds))/len(odds)).tolist()
    return (implied / s).tolist()

def remove_vig_shin(odds, tol=1e-9, maxiter=200):
    odds = np.array(odds, dtype=float)
    if np.any(odds <= 1): raise ValueError('Odds must be >1')
    p_raw = 1.0 / odds
    M = len(odds)
    if abs(p_raw.sum()-1.0) < 1e-12:
        return p_raw.tolist()
    z_low, z_high = 0.0, min(p_raw)-1e-12
    def f(z):
        denom = 1 - z*M
        if denom <= 0: return 1e9
        p = (p_raw - z) / denom
        return p.sum() - 1.0
    for _ in range(maxiter):
        mid = 0.5*(z_low+z_high)
        val = f(mid)
        if abs(val) < tol:
            z = mid; break
        if val > 0: z_low = mid
        else: z_high = mid
    else:
        z = mid
    denom = 1 - z*M
    p_hat = (p_raw - z) / denom
    p_hat = np.clip(p_hat, 0, 1)
    p_hat = p_hat / p_hat.sum()
    return p_hat.tolist()
