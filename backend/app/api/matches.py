from datetime import date, timedelta
from typing import Any, Optional

from fastapi import APIRouter, Query

from app.football.api_football_client import ApiFootballClient
from app.football.tracked import (
    ARGENTINA_PRIMERA_TEAMS,
    TRACKED_LEAGUES,
    UEFA_CHAMPIONS_TEAMS,
)

router = APIRouter()
client = ApiFootballClient()

STAT_KEYS = {
    "Shots on Goal": "shots_on_goal",
    "Shots off Goal": "shots_off_goal",
    "Total Shots": "total_shots",
    "Blocked Shots": "blocked_shots",
    "Corner Kicks": "corners",
    "Ball Possession": "possession",
    "Goalkeeper Saves": "goalkeeper_saves",
    "Throwins": "throwins",
    "Fouls": "fouls",
    "Offsides": "offsides",
}

INTERESTING_ODDS_TERMS = (
    "match winner",
    "goals",
    "over/under",
    "both teams score",
    "corners",
    "shots",
    "throw",
)

ARGENTINA_TEAM_COMPETITION_COUNTRIES = {"Argentina", "World"}
UEFA_TEAM_COMPETITION_COUNTRIES = {
    "Austria",
    "Belgium",
    "Croatia",
    "Czech-Republic",
    "Denmark",
    "England",
    "France",
    "Germany",
    "Greece",
    "Italy",
    "Netherlands",
    "Norway",
    "Portugal",
    "Scotland",
    "Spain",
    "Switzerland",
    "Turkey",
    "World",
}


def _team(team: Optional[dict[str, Any]]) -> dict[str, Any]:
    team = team or {}
    return {
        "id": team.get("id"),
        "name": team.get("name") or "Sin dato",
        "logo": team.get("logo"),
    }


def _format_fixture(item: dict[str, Any]) -> dict[str, Any]:
    fixture = item.get("fixture", {})
    league = item.get("league", {})
    teams = item.get("teams", {})
    status = fixture.get("status", {})

    return {
        "match_id": fixture.get("id"),
        "date": fixture.get("date"),
        "timestamp": fixture.get("timestamp"),
        "venue": (fixture.get("venue") or {}).get("name"),
        "status": {
            "long": status.get("long"),
            "short": status.get("short"),
            "elapsed": status.get("elapsed"),
        },
        "league": {
            "id": league.get("id"),
            "name": league.get("name"),
            "country": league.get("country"),
            "logo": league.get("logo"),
            "season": league.get("season"),
            "round": league.get("round"),
        },
        "home_team": _team(teams.get("home")),
        "away_team": _team(teams.get("away")),
        "goals": item.get("goals"),
    }


def _normalize_name(value: Any) -> str:
    return str(value or "").lower().replace("-", " ").strip()


def _is_tracked_fixture(item: dict[str, Any], league_filter: Optional[int]) -> bool:
    league = item.get("league") or {}
    teams = item.get("teams") or {}
    home = _normalize_name((teams.get("home") or {}).get("name"))
    away = _normalize_name((teams.get("away") or {}).get("name"))
    league_country = league.get("country")

    if league_filter:
        return league.get("id") == league_filter

    tracked_league_ids = {item["id"] for item in TRACKED_LEAGUES}
    has_argentina_team = home in ARGENTINA_PRIMERA_TEAMS or away in ARGENTINA_PRIMERA_TEAMS
    has_uefa_team = home in UEFA_CHAMPIONS_TEAMS or away in UEFA_CHAMPIONS_TEAMS

    return (
        league.get("id") in tracked_league_ids
        or (
            has_argentina_team
            and league_country in ARGENTINA_TEAM_COMPETITION_COUNTRIES
        )
        or (
            has_uefa_team
            and league_country in UEFA_TEAM_COMPETITION_COUNTRIES
        )
    )


def _percent(value: Any) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return round(value)
    cleaned = str(value).replace("%", "").strip()
    try:
        return round(float(cleaned))
    except ValueError:
        return None


def _decimal(value: Any) -> Optional[float]:
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _implied_probability(decimal_odd: Optional[float]) -> Optional[int]:
    if not decimal_odd or decimal_odd <= 1:
        return None
    return round((1 / decimal_odd) * 100)


def _confidence(probability: Optional[int], odd: Optional[float]) -> str:
    if probability is None:
        return "baja"
    if probability >= 70 and (odd is None or odd <= 1.65):
        return "alta"
    if probability >= 55 and (odd is None or odd <= 2.25):
        return "media"
    return "baja"


def _value_gap(probability: Optional[int], odd: Optional[float]) -> Optional[int]:
    implied = _implied_probability(odd)
    if probability is None or implied is None:
        return None
    return probability - implied


def _with_pick_context(pick: dict[str, Any]) -> dict[str, Any]:
    probability = pick.get("probability")
    odd = pick.get("odd")
    gap = _value_gap(probability, odd)
    confidence = _confidence(probability, odd)

    pick["confidence"] = confidence
    pick["value_gap"] = gap
    pick["stake"] = {
        "alta": "1 unidad",
        "media": "0.5 unidad",
        "baja": "0.25 unidad",
    }[confidence]
    pick["explanation"] = (
        f"{pick.get('market')} en {pick.get('match')}: "
        f"probabilidad {probability if probability is not None else 'S/D'}%, "
        f"cuota {odd if odd is not None else 'S/D'}"
        + (f", valor {gap:+d}%" if gap is not None else "")
        + f". Confianza {confidence}."
    )
    return pick


def _normalize_statistics(raw_stats: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}

    for team_stats in raw_stats:
        team = team_stats.get("team") or {}
        side = "home" if not result.get("home") else "away"
        result[side] = {
            "team": _team(team),
            "stats": {},
        }

        for item in team_stats.get("statistics", []):
            key = STAT_KEYS.get(item.get("type"))
            if key:
                result[side]["stats"][key] = item.get("value")

    return result


def _normalize_odds(raw_odds: list[dict[str, Any]]) -> list[dict[str, Any]]:
    markets: list[dict[str, Any]] = []

    for event in raw_odds:
        for bookmaker in event.get("bookmakers", []):
            bookmaker_name = bookmaker.get("name")
            for bet in bookmaker.get("bets", []):
                market_name = str(bet.get("name") or "")
                if not any(term in market_name.lower() for term in INTERESTING_ODDS_TERMS):
                    continue

                values = []
                for item in bet.get("values", [])[:8]:
                    odd = _decimal(item.get("odd"))
                    values.append(
                        {
                            "label": item.get("value"),
                            "odd": odd,
                            "implied_probability": _implied_probability(odd),
                        }
                    )

                if values:
                    markets.append(
                        {
                            "bookmaker": bookmaker_name,
                            "market": market_name,
                            "values": values,
                        }
                    )

    return markets[:12]


def _today_tracked_fixtures(
    match_date: str,
    league: Optional[int],
    season: Optional[int],
    timezone: str,
    refresh: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if league and season:
        fixtures = client.fixtures_by_date(match_date, league, season, timezone, refresh)
        return fixtures, [{"id": league, "season": season}]

    fixtures = [
        item
        for item in client.fixtures_by_date(match_date, None, None, timezone, refresh)
        if _is_tracked_fixture(item, league)
    ]
    return fixtures, list(TRACKED_LEAGUES)


def _match_title(fixture: dict[str, Any]) -> str:
    teams = fixture.get("teams") or {}
    home = ((teams.get("home") or {}).get("name")) or "Local"
    away = ((teams.get("away") or {}).get("name")) or "Visitante"
    return f"{home} vs {away}"


def _market_value(
    markets: list[dict[str, Any]],
    market_name: str,
    value_label: str,
) -> Optional[dict[str, Any]]:
    for market in markets:
        if market.get("market") != market_name:
            continue
        for value in market.get("values", []):
            if str(value.get("label")) == value_label:
                return {
                    "bookmaker": market.get("bookmaker"),
                    "market": market.get("market"),
                    "label": value.get("label"),
                    "odd": value.get("odd"),
                    "implied_probability": value.get("implied_probability"),
                }
    return None


def _market_category(market_name: Any) -> str:
    name = str(market_name or "").lower()
    if "corner" in name:
        return "corners"
    if "shot" in name:
        return "tiros"
    if "throw" in name:
        return "saques de banda"
    if "both teams score" in name:
        return "ambos anotan"
    if "goal" in name or "total" in name:
        return "goles"
    if "winner" in name or "result" in name:
        return "resultado"
    return "otros"


def _pick_from_prediction(
    fixture: dict[str, Any],
    prediction: Optional[dict[str, Any]],
    markets: list[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    if not prediction:
        return None

    percent = (prediction.get("predictions") or {}).get("percent") or {}
    raw_options = [
        ("Home", "Gana local", _percent(percent.get("home"))),
        ("Draw", "Empate", _percent(percent.get("draw"))),
        ("Away", "Gana visitante", _percent(percent.get("away"))),
    ]
    options = []
    for label, text, probability in raw_options:
        market_value = _market_value(markets, "Match Winner", label) or {}
        odd = market_value.get("odd")
        if probability:
            options.append((label, text, probability, odd, market_value))

    if not options:
        return None

    label, text, probability, odd, market_value = max(
        options,
        key=lambda item: (
            item[2],
            -abs((item[3] or 2.0) - 1.65),
        ),
    )
    return _with_pick_context({
        "fixture_id": (fixture.get("fixture") or {}).get("id"),
        "match": _match_title(fixture),
        "league": (fixture.get("league") or {}).get("name"),
        "pick": text,
        "market": "Ganador del partido",
        "source_market": "Match Winner",
        "category": "resultado",
        "probability": probability,
        "odd": odd,
        "bookmaker": market_value.get("bookmaker"),
        "reason": "Mayor probabilidad del modelo API-FOOTBALL",
    })


def _market_picks(
    fixture: dict[str, Any],
    markets: list[dict[str, Any]],
    min_odd: float,
    max_odd: float,
    limit: int = 4,
) -> list[dict[str, Any]]:
    picks = []
    preferred_terms = ("Goals", "Both Teams Score", "Corners", "Shots", "Throw")

    for market in markets:
        if not any(term in str(market.get("market")) for term in preferred_terms):
            continue
        for value in market.get("values", []):
            odd = value.get("odd")
            if odd is None or odd < min_odd or odd > max_odd:
                continue
            picks.append(
                _with_pick_context({
                    "fixture_id": (fixture.get("fixture") or {}).get("id"),
                    "match": _match_title(fixture),
                    "league": (fixture.get("league") or {}).get("name"),
                    "pick": str(value.get("label")),
                    "market": market.get("market"),
                    "source_market": market.get("market"),
                    "category": _market_category(market.get("market")),
                    "probability": value.get("implied_probability"),
                    "odd": odd,
                    "bookmaker": market.get("bookmaker"),
                    "reason": "Probabilidad implicita calculada desde cuota decimal",
                })
            )

    return sorted(picks, key=lambda item: item.get("odd") or 0)[:limit]


def _make_combo(name: str, risk: str, picks: list[dict[str, Any]]) -> dict[str, Any]:
    selected = []
    used_fixtures = set()
    used_categories = set()
    category_priority = [
        "goles",
        "corners",
        "tiros",
        "saques de banda",
        "ambos anotan",
        "resultado",
    ]

    for category in category_priority:
        for pick in picks:
            if pick.get("odd") is None or pick.get("probability") is None:
                continue
            if pick.get("category") in used_categories:
                continue
            if pick.get("category") != category:
                continue
            selected.append(pick)
            used_fixtures.add(pick.get("fixture_id"))
            used_categories.add(pick.get("category"))
            break
        if len(selected) == 3:
            break

    for pick in picks:
        fixture_id = pick.get("fixture_id")
        if pick.get("odd") is None or pick.get("probability") is None:
            continue
        if pick.get("category") in used_categories:
            continue
        selected.append(pick)
        used_fixtures.add(fixture_id)
        used_categories.add(pick.get("category"))
        if len(selected) == 3:
            break

    combined_odd = 1.0
    has_all_odds = True
    combined_probability = 1.0
    has_all_probabilities = True

    for pick in selected:
        if pick.get("odd"):
            combined_odd *= pick["odd"]
        else:
            has_all_odds = False

        if pick.get("probability") is not None:
            combined_probability *= pick["probability"] / 100
        else:
            has_all_probabilities = False

    return {
        "name": name,
        "risk": risk,
        "picks": selected,
        "combined_odd": round(combined_odd, 2) if has_all_odds and selected else None,
        "estimated_probability": (
            round(combined_probability * 100, 1)
            if has_all_probabilities and selected
            else None
        ),
    }


def _easy_market_fallback(
    fixture: dict[str, Any],
    markets: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    picks = []
    for market in markets:
        if market.get("market") not in {
            "Goals Over/Under",
            "Both Teams Score",
            "Corners Over Under",
        }:
            continue
        for value in market.get("values", []):
            odd = value.get("odd")
            probability = value.get("implied_probability")
            if odd is None or probability is None:
                continue
            if 1.2 <= odd <= 1.65 and probability >= 60:
                picks.append(
                    _with_pick_context({
                        "fixture_id": (fixture.get("fixture") or {}).get("id"),
                        "match": _match_title(fixture),
                        "league": (fixture.get("league") or {}).get("name"),
                        "pick": str(value.get("label")),
                        "market": market.get("market"),
                        "source_market": market.get("market"),
                        "category": _market_category(market.get("market")),
                        "probability": probability,
                        "odd": odd,
                        "bookmaker": market.get("bookmaker"),
                        "reason": "Cuota baja con probabilidad implicita alta",
                    })
                )
    return sorted(picks, key=lambda item: item.get("probability") or 0, reverse=True)


def _result_summary(fixture: dict[str, Any]) -> dict[str, Any]:
    teams = fixture.get("teams") or {}
    goals = fixture.get("goals") or {}
    home = (teams.get("home") or {}).get("name") or "Local"
    away = (teams.get("away") or {}).get("name") or "Visitante"
    home_goals = goals.get("home")
    away_goals = goals.get("away")

    winner = "Empate"
    if home_goals is not None and away_goals is not None:
        if home_goals > away_goals:
            winner = home
        elif away_goals > home_goals:
            winner = away

    total_goals = None
    if home_goals is not None and away_goals is not None:
        total_goals = home_goals + away_goals

    return {
        "score": f"{home_goals}-{away_goals}"
        if home_goals is not None and away_goals is not None
        else "S/D",
        "winner": winner,
        "total_goals": total_goals,
        "both_scored": bool(home_goals and away_goals),
    }


@router.get("/today")
def today_matches(
    date_param: Optional[str] = Query(default=None, alias="date"),
    league: Optional[int] = None,
    season: Optional[int] = None,
    timezone: str = "America/Argentina/Buenos_Aires",
    refresh: bool = False,
):
    try:
        match_date = date_param or date.today().isoformat()
        fixtures, applied_leagues = _today_tracked_fixtures(
            match_date, league, season, timezone, refresh
        )

        return {
            "ok": True,
            "date": match_date,
            "leagues": applied_leagues,
            "count": len(fixtures),
            "matches": [_format_fixture(item) for item in fixtures],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "matches": []}


@router.get("/combinations")
def combinations(
    date_param: Optional[str] = Query(default=None, alias="date"),
    timezone: str = "America/Argentina/Buenos_Aires",
    refresh: bool = False,
):
    try:
        match_date = date_param or date.today().isoformat()
        fixtures, _ = _today_tracked_fixtures(match_date, None, None, timezone, refresh)

        easy_picks = []
        medium_picks = []
        hard_picks = []
        warnings = []

        for fixture in fixtures[:3]:
            fixture_id = (fixture.get("fixture") or {}).get("id")
            if not fixture_id:
                continue

            prediction = None
            markets = []

            try:
                prediction = client.prediction(fixture_id, refresh)
            except Exception as exc:
                warnings.append(f"{fixture_id} prediccion: {exc}")

            try:
                markets = _normalize_odds(client.fixture_odds(fixture_id, refresh))
            except Exception as exc:
                warnings.append(f"{fixture_id} cuotas: {exc}")

            prediction_pick = _pick_from_prediction(fixture, prediction, markets)
            if (
                prediction_pick
                and prediction_pick.get("probability", 0) >= 42
                and (
                    prediction_pick.get("odd") is None
                    or prediction_pick.get("odd") <= 2.15
                )
            ):
                easy_picks.append(prediction_pick)
            easy_picks.extend(_easy_market_fallback(fixture, markets)[:2])

            medium_picks.extend(_market_picks(fixture, markets, 1.55, 2.25, limit=3))
            hard_picks.extend(_market_picks(fixture, markets, 2.3, 6.5, limit=3))

        easy_picks = sorted(
            easy_picks,
            key=lambda item: (
                item.get("probability") or 0,
                -abs((item.get("odd") or 1.5) - 1.45),
            ),
            reverse=True,
        )
        medium_picks = sorted(
            medium_picks,
            key=lambda item: abs((item.get("odd") or 1.9) - 1.9),
        )
        hard_picks = sorted(
            hard_picks,
            key=lambda item: item.get("odd") or 0,
            reverse=True,
        )

        return {
            "ok": True,
            "date": match_date,
            "matches_considered": len(fixtures),
            "combinations": [
                _make_combo("Facil", "bajo", easy_picks),
                _make_combo("Mas o menos", "medio", medium_picks),
                _make_combo("Muy dificil", "alto", hard_picks),
            ],
            "warnings": warnings[:8],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "combinations": []}


@router.get("/best-picks")
def best_picks(
    date_param: Optional[str] = Query(default=None, alias="date"),
    timezone: str = "America/Argentina/Buenos_Aires",
    refresh: bool = False,
):
    combo_response = combinations(date_param, timezone, refresh)
    if not combo_response.get("ok"):
        return {"ok": False, "error": combo_response.get("error"), "picks": []}

    picks = []
    seen = set()
    for combo in combo_response.get("combinations", []):
        for pick in combo.get("picks", []):
            key = (pick.get("fixture_id"), pick.get("market"), pick.get("pick"))
            if key in seen:
                continue
            seen.add(key)
            pick["combo_name"] = combo.get("name")
            picks.append(pick)

    picks = sorted(
        picks,
        key=lambda item: (
            item.get("confidence") == "alta",
            item.get("value_gap") or -99,
            item.get("probability") or 0,
        ),
        reverse=True,
    )
    return {
        "ok": True,
        "date": combo_response.get("date"),
        "picks": picks[:10],
    }


@router.get("/history")
def history(
    days: int = 3,
    timezone: str = "America/Argentina/Buenos_Aires",
    refresh: bool = False,
):
    try:
        days = max(1, min(days, 7))
        results = []
        today = date.today()

        for offset in range(1, days + 1):
            match_date = (today - timedelta(days=offset)).isoformat()
            fixtures, _ = _today_tracked_fixtures(
                match_date, None, None, timezone, refresh
            )
            for fixture in fixtures:
                status = ((fixture.get("fixture") or {}).get("status") or {}).get("short")
                if status not in {"FT", "AET", "PEN"}:
                    continue
                formatted = _format_fixture(fixture)
                formatted["result"] = _result_summary(fixture)
                results.append(formatted)

        return {
            "ok": True,
            "days": days,
            "count": len(results),
            "matches": results,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "matches": []}


@router.get("/{fixture_id}/stats")
def stats(fixture_id: int, refresh: bool = False):
    try:
        raw_stats = client.fixture_statistics(fixture_id, refresh)
        return {
            "ok": True,
            "match_id": fixture_id,
            "statistics": _normalize_statistics(raw_stats),
            "raw_count": len(raw_stats),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "match_id": fixture_id}


@router.get("/{fixture_id}/odds")
def odds(fixture_id: int, refresh: bool = False):
    try:
        raw_odds = client.fixture_odds(fixture_id, refresh)
        return {
            "ok": True,
            "match_id": fixture_id,
            "markets": _normalize_odds(raw_odds),
            "raw_count": len(raw_odds),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "match_id": fixture_id}


@router.get("/{fixture_id}/analysis")
def analysis(fixture_id: int, refresh: bool = False):
    prediction_error = None
    stats_error = None
    odds_error = None

    prediction = None
    statistics = {}
    markets = []

    try:
        prediction = client.prediction(fixture_id, refresh)
    except Exception as exc:
        prediction_error = str(exc)

    try:
        statistics = _normalize_statistics(client.fixture_statistics(fixture_id, refresh))
    except Exception as exc:
        stats_error = str(exc)

    try:
        markets = _normalize_odds(client.fixture_odds(fixture_id, refresh))
    except Exception as exc:
        odds_error = str(exc)

    predictions = (prediction or {}).get("predictions", {})
    percent = predictions.get("percent", {})

    return {
        "ok": bool(prediction or statistics or markets),
        "match_id": fixture_id,
        "errors": {
            "prediction": prediction_error,
            "statistics": stats_error,
            "odds": odds_error,
        },
        "winner": predictions.get("winner"),
        "advice": predictions.get("advice"),
        "under_over": predictions.get("under_over"),
        "goals": predictions.get("goals"),
        "probabilities": {
            "home_win": _percent(percent.get("home")),
            "draw": _percent(percent.get("draw")),
            "away_win": _percent(percent.get("away")),
        },
        "comparison": (prediction or {}).get("comparison"),
        "teams": (prediction or {}).get("teams"),
        "league": (prediction or {}).get("league"),
        "statistics": statistics,
        "odds_markets": markets,
    }


@router.get("/{fixture_id}/probabilities")
def probabilities(fixture_id: int, refresh: bool = False):
    try:
        prediction = client.prediction(fixture_id, refresh)
        if not prediction:
            return {
                "ok": False,
                "error": "No hay predicciones disponibles para este partido",
                "match_id": fixture_id,
            }

        predictions = prediction.get("predictions", {})
        percent = predictions.get("percent", {})

        return {
            "ok": True,
            "match_id": fixture_id,
            "winner": predictions.get("winner"),
            "advice": predictions.get("advice"),
            "under_over": predictions.get("under_over"),
            "goals": predictions.get("goals"),
            "probabilities": {
                "home_win": _percent(percent.get("home")),
                "draw": _percent(percent.get("draw")),
                "away_win": _percent(percent.get("away")),
            },
            "comparison": prediction.get("comparison"),
            "teams": prediction.get("teams"),
            "league": prediction.get("league"),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "match_id": fixture_id}
