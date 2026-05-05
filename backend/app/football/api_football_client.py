import json
import os
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

_MEMORY_CACHE: Dict[str, Dict[str, Any]] = {}


class ApiFootballClient:
    def __init__(self):
        self.key = os.environ.get("API_FOOTBALL_KEY", "")
        self.base = "https://v3.football.api-sports.io"
        self.cache_dir = Path(os.environ.get("API_FOOTBALL_CACHE_DIR", ".api_cache"))
        self.cache_dir.mkdir(exist_ok=True)

    def _cache_key(self, path: str, params: Dict[str, Any]) -> str:
        raw = f"{path}:{json.dumps(params, sort_keys=True)}"
        safe = "".join(char if char.isalnum() else "_" for char in raw)
        return safe[:180]

    def _cache_path(self, path: str, params: Dict[str, Any]) -> Path:
        return self.cache_dir / f"{self._cache_key(path, params)}.json"

    def _read_cache(self, path: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        cache_key = self._cache_key(path, params)
        if cache_key in _MEMORY_CACHE:
            return _MEMORY_CACHE[cache_key]

        cache_path = self._cache_path(path, params)
        if not cache_path.exists():
            return None

        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            _MEMORY_CACHE[cache_key] = payload
            return payload
        except (OSError, json.JSONDecodeError):
            return None

    def _write_cache(self, path: str, params: Dict[str, Any], payload: Dict[str, Any]) -> None:
        cache_key = self._cache_key(path, params)
        _MEMORY_CACHE[cache_key] = payload
        self._cache_path(path, params).write_text(
            json.dumps(payload, ensure_ascii=False),
            encoding="utf-8",
        )

    def _get(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        refresh: bool = False,
    ) -> Dict[str, Any]:
        if not self.key:
            raise RuntimeError("API_FOOTBALL_KEY not set")

        params = params or {}
        cached = self._read_cache(path, params)
        if cached and not refresh:
            return cached

        response = requests.get(
            f"{self.base}{path}",
            headers={"x-apisports-key": self.key},
            params=params,
            timeout=12,
        )
        response.raise_for_status()
        payload = response.json()

        errors = payload.get("errors")
        if errors:
            if cached:
                return cached
            raise RuntimeError(f"API-FOOTBALL error: {errors}")

        self._write_cache(path, params, payload)
        return payload

    def fixtures_by_date(
        self,
        match_date: Optional[str] = None,
        league: Optional[int] = None,
        season: Optional[int] = None,
        timezone: str = "America/Argentina/Buenos_Aires",
        refresh: bool = False,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "date": match_date or date.today().isoformat(),
            "timezone": timezone,
        }
        if league:
            params["league"] = league
        if season:
            params["season"] = season

        return self._get("/fixtures", params, refresh=refresh).get("response", [])

    def prediction(self, fixture_id: int, refresh: bool = False) -> Optional[Dict[str, Any]]:
        response = self._get(
            "/predictions",
            {"fixture": fixture_id},
            refresh=refresh,
        ).get("response", [])
        return response[0] if response else None

    def fixture_statistics(self, fixture_id: int, refresh: bool = False) -> List[Dict[str, Any]]:
        return self._get(
            "/fixtures/statistics",
            {"fixture": fixture_id},
            refresh=refresh,
        ).get("response", [])

    def fixture_odds(self, fixture_id: int, refresh: bool = False) -> List[Dict[str, Any]]:
        return self._get(
            "/odds",
            {"fixture": fixture_id},
            refresh=refresh,
        ).get("response", [])
