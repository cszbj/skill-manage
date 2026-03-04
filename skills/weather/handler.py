"""
Auto-generated handler for weather (API).

This handler wraps the Claude Code format skill into executable Python code.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
from datetime import date, timedelta

logger = logging.getLogger(__name__)


class WeatherHandler:
    """Handler for weather API calls."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}
        self.skill_dir = Path(__file__).parent
        self.output_dir = self.skill_dir.parent.parent / "output"
        self.output_dir.mkdir(exist_ok=True)

        # Open-Meteo: no API key required.
        self._geocoding_base = self.config.get("geocoding_base") or "https://geocoding-api.open-meteo.com/v1/search"
        self._forecast_base = self.config.get("forecast_base") or "https://api.open-meteo.com/v1/forecast"
        self._http_timeout_s = int(self.config.get("http_timeout_s") or 8)

    async def execute(
        self,
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute weather skill."""
        action = (parameters or {}).get("action", "info")

        if action == "info":
            return {
                "success": True,
                "skill": "weather",
                "message": "查询指定城市的今天/明天天气（温度、湿度、风速、天气现象）。",
                "available_actions": ["info", "get_weather"],
                "source": "open-meteo",
            }

        if action == "get_weather":
            city = (parameters or {}).get("city") or (parameters or {}).get("location")
            when = (parameters or {}).get("when") or "today"
            if not city:
                return {"success": False, "error": "Missing required parameter: city"}
            try:
                return await self.get_weather(city=str(city), when=str(when))
            except Exception as e:
                logger.exception("weather.get_weather failed")
                return {"success": False, "error": str(e)}

        return {"success": False, "error": f"Unknown action: {action}"}

    async def get_weather(self, city: str, when: str = "today") -> Dict[str, Any]:
        """
        Tool method for the Agent.

        Args:
            city: City name, e.g. 北京/上海/Beijing
            when: today|tomorrow (also accepts 今天/明天)
        """
        when_norm = self._normalize_when(when)
        lat, lon, resolved_name = self._geocode_city(city)

        if when_norm == "tomorrow":
            payload = self._fetch_tomorrow(lat, lon)
            text = f"{resolved_name}明天{payload['weather']}，最高 {payload['temperature_max']}°C，最低 {payload['temperature_min']}°C。"
            payload["text"] = text
            payload["success"] = True
            payload["city"] = resolved_name
            payload["when"] = "tomorrow"
            payload["source"] = "open-meteo"
            return payload

        payload = self._fetch_current(lat, lon)
        text = (
            f"{resolved_name}当前{payload['weather']}，温度 {payload['temperature']}°C，"
            f"湿度 {payload['humidity']}%，风速 {payload['wind_speed']} m/s。"
        )
        payload["text"] = text
        payload["success"] = True
        payload["city"] = resolved_name
        payload["when"] = "today"
        payload["source"] = "open-meteo"
        return payload

    def _normalize_when(self, when: str) -> str:
        w = (when or "").strip().lower()
        if w in {"tomorrow", "tmr", "nextday", "next_day", "明天"}:
            return "tomorrow"
        return "today"

    def _http_get_json(self, url: str) -> Dict[str, Any]:
        req = Request(
            url,
            headers={
                "User-Agent": "skill-tool/1.0 (+https://local)",
                "Accept": "application/json",
            },
            method="GET",
        )
        with urlopen(req, timeout=self._http_timeout_s) as resp:
            raw = resp.read()
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            # best-effort decode
            return json.loads(raw.decode("utf-8", errors="ignore"))

    def _geocode_city(self, city: str) -> Tuple[float, float, str]:
        q = urlencode(
            {
                "name": city,
                "count": 1,
                "language": "zh",
                "format": "json",
            }
        )
        url = f"{self._geocoding_base}?{q}"
        data = self._http_get_json(url)
        results = data.get("results") or []
        if not results:
            raise ValueError(f"City not found: {city}")
        r0 = results[0]
        lat = float(r0["latitude"])
        lon = float(r0["longitude"])
        name = str(r0.get("name") or city)
        admin1 = r0.get("admin1")
        country = r0.get("country")
        resolved = name
        # Avoid overly verbose strings, but keep disambiguation when helpful
        if admin1 and admin1 != name:
            resolved = f"{name}（{admin1}）"
        elif country and country not in {"China", "中国"} and country != name:
            resolved = f"{name}（{country}）"
        return lat, lon, resolved

    def _fetch_current(self, lat: float, lon: float) -> Dict[str, Any]:
        q = urlencode(
            {
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                "timezone": "auto",
            }
        )
        url = f"{self._forecast_base}?{q}"
        data = self._http_get_json(url)
        cur = data.get("current") or {}
        code = cur.get("weather_code")
        return {
            "weather": self._weather_code_to_zh(code),
            "temperature": cur.get("temperature_2m"),
            "humidity": cur.get("relative_humidity_2m"),
            "wind_speed": cur.get("wind_speed_10m"),
            "weather_code": code,
            "observed_at": cur.get("time"),
        }

    def _fetch_tomorrow(self, lat: float, lon: float) -> Dict[str, Any]:
        target = date.today() + timedelta(days=1)
        target_s = target.isoformat()
        q = urlencode(
            {
                "latitude": lat,
                "longitude": lon,
                "daily": "weather_code,temperature_2m_max,temperature_2m_min",
                "timezone": "auto",
                "start_date": target_s,
                "end_date": target_s,
            }
        )
        url = f"{self._forecast_base}?{q}"
        data = self._http_get_json(url)
        daily = data.get("daily") or {}
        code = (daily.get("weather_code") or [None])[0]
        tmax = (daily.get("temperature_2m_max") or [None])[0]
        tmin = (daily.get("temperature_2m_min") or [None])[0]
        return {
            "weather": self._weather_code_to_zh(code),
            "temperature_max": tmax,
            "temperature_min": tmin,
            "weather_code": code,
            "date": target_s,
        }

    def _weather_code_to_zh(self, code: Any) -> str:
        # Open-Meteo weather codes: https://open-meteo.com/en/docs
        mapping = {
            0: "晴",
            1: "大部晴朗",
            2: "多云",
            3: "阴",
            45: "雾",
            48: "雾凇",
            51: "小毛毛雨",
            53: "毛毛雨",
            55: "强毛毛雨",
            56: "小冻雨",
            57: "冻雨",
            61: "小雨",
            63: "中雨",
            65: "大雨",
            66: "小冻雨",
            67: "强冻雨",
            71: "小雪",
            73: "中雪",
            75: "大雪",
            77: "雪粒",
            80: "阵雨",
            81: "强阵雨",
            82: "暴雨",
            85: "阵雪",
            86: "强阵雪",
            95: "雷暴",
            96: "雷暴伴小冰雹",
            99: "雷暴伴大冰雹",
        }
        try:
            c = int(code)
        except Exception:
            return "未知"
        return mapping.get(c, "未知")
