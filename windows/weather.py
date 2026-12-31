"""Zero-dependency live weather fetcher for Haneul Dash (Open-Meteo, no API key required)."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Tuple

PRESET_CITIES: Dict[str, Tuple[str, float, float]] = {
    "tokyo": ("도쿄", 35.6762, 139.6503),
    "osaka": ("오사카", 34.6937, 135.5023),
    "fukuoka": ("후쿠오카", 33.5902, 130.4017),
    "sapporo": ("삿포로", 43.0618, 141.3545),
    "seoul": ("서울", 37.5665, 126.9780),
    "busan": ("부산", 35.1796, 129.0756),
}

_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_GEO_CACHE: Optional[Tuple[str, float, float]] = None
CACHE_TTL_SEC = 600.0


def _wmo_to_korean(code: int) -> Tuple[str, str]:
    if code == 0:
        return "☀️", "맑음"
    if code in (1, 2):
        return "🌤", "구름 조금"
    if code == 3:
        return "☁️", "흐림"
    if code in (45, 48):
        return "🌫", "안개"
    if code in (51, 53, 55, 56, 57):
        return "🌦", "이슬비"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "🌧", "비"
    if code in (71, 73, 75, 77, 85, 86):
        return "❄️", "눈"
    if code in (95, 96, 99):
        return "⛈", "천둥번개"
    return "🌤", "맑음"


def _fetch_json(url: str, timeout: float = 6.0) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "HaneulDeck/1.4.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _resolve_location(city_key: str) -> Tuple[str, float, float]:
    global _GEO_CACHE
    key = (city_key or "auto").strip().lower()
    if key in PRESET_CITIES:
        return PRESET_CITIES[key]

    if key and key != "auto":
        try:
            q = urllib.parse.quote(city_key.strip())
            geo = _fetch_json(
                f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=ko&format=json",
                timeout=5.0,
            )
            results = geo.get("results") or []
            if results:
                r = results[0]
                return str(r.get("name") or city_key), float(r["latitude"]), float(r["longitude"])
        except Exception:
            pass

    if _GEO_CACHE is not None:
        return _GEO_CACHE

    try:
        ip_info = _fetch_json("http://ip-api.com/json/?fields=status,city,lat,lon", timeout=4.0)
        if ip_info.get("status") == "success":
            name = str(ip_info.get("city") or "현재 위치")
            _GEO_CACHE = (name, float(ip_info["lat"]), float(ip_info["lon"]))
            return _GEO_CACHE
    except Exception:
        pass

    return PRESET_CITIES["tokyo"]


def get_weather(city_key: str = "auto") -> Dict[str, Any]:
    cache_key = (city_key or "auto").strip().lower()
    now = time.time()
    cached = _CACHE.get(cache_key)
    if cached and (now - cached[0]) < CACHE_TTL_SEC:
        return cached[1]

    city_name, lat, lon = _resolve_location(cache_key)
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat:.4f}&longitude={lon:.4f}"
        "&current=temperature_2m,apparent_temperature,weather_code"
        "&daily=temperature_2m_max,temperature_2m_min"
        "&timezone=auto&forecast_days=1"
    )
    try:
        data = _fetch_json(url, timeout=6.0)
        cur = data.get("current") or {}
        daily = data.get("daily") or {}
        code = int(cur.get("weather_code", 0))
        icon, label = _wmo_to_korean(code)
        highs = daily.get("temperature_2m_max") or []
        lows = daily.get("temperature_2m_min") or []
        result = {
            "ok": True,
            "city": city_name,
            "tempC": round(float(cur.get("temperature_2m", 0.0)), 1),
            "feelsLikeC": round(float(cur.get("apparent_temperature", 0.0)), 1),
            "highC": round(float(highs[0]), 1) if highs else None,
            "lowC": round(float(lows[0]), 1) if lows else None,
            "weatherCode": code,
            "icon": icon,
            "label": label,
        }
        _CACHE[cache_key] = (now, result)
        return result
    except Exception:
        return {
            "ok": False,
            "city": city_name,
            "tempC": None,
            "feelsLikeC": None,
            "highC": None,
            "lowC": None,
            "weatherCode": -1,
            "icon": "🌤",
            "label": "날씨 확인 불가",
        }
