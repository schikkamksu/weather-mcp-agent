"""Weather data broker module for Open-Meteo API.

This module handles all HTTP requests and data parsing for weather data,
returning clean Python dictionaries to the MCP server.
"""

import httpx
from typing import Dict, Any, List, Optional
from datetime import datetime


class WeatherBroker:
    """Adapter for Open-Meteo weather API."""
    
    BASE_URL = "https://api.open-meteo.com/v1"
    
    def __init__(self):
        self.client = httpx.Client(timeout=30.0)
    
    def geocode(self, location: str) -> Dict[str, Any]:
        """Convert location name to coordinates.
        
        Args:
            location: City name or location string
            
        Returns:
            Dictionary with latitude, longitude, and location details
        """
        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {"name": location, "count": 1, "language": "en", "format": "json"}
        
        response = self.client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if not data.get("results"):
            raise ValueError(f"Location '{location}' not found")
        
        result = data["results"][0]
        return {
            "latitude": result["latitude"],
            "longitude": result["longitude"],
            "name": result["name"],
            "country": result.get("country", "Unknown"),
            "admin1": result.get("admin1", ""),
        }
    
    def get_current_weather(self, latitude: float, longitude: float) -> Dict[str, Any]:
        """Fetch current weather conditions.
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            
        Returns:
            Dictionary with current weather data
        """
        url = f"{self.BASE_URL}/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "precipitation",
                "weather_code",
                "wind_speed_10m",
                "wind_direction_10m",
            ],
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
        }
        
        response = self.client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        current = data["current"]
        return {
            "time": current["time"],
            "temperature": current["temperature_2m"],
            "feels_like": current["apparent_temperature"],
            "humidity": current["relative_humidity_2m"],
            "precipitation": current["precipitation"],
            "weather_code": current["weather_code"],
            "wind_speed": current["wind_speed_10m"],
            "wind_direction": current["wind_direction_10m"],
        }
    
    def get_forecast(self, latitude: float, longitude: float, days: int = 7) -> Dict[str, Any]:
        """Fetch weather forecast.
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            days: Number of forecast days (default 7)
            
        Returns:
            Dictionary with forecast data
        """
        url = f"{self.BASE_URL}/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "daily": [
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_sum",
                "precipitation_probability_max",
                "weather_code",
                "wind_speed_10m_max",
            ],
            "forecast_days": days,
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
        }
        
        response = self.client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        daily = data["daily"]
        forecast_days = []
        
        for i in range(len(daily["time"])):
            forecast_days.append({
                "date": daily["time"][i],
                "temp_max": daily["temperature_2m_max"][i],
                "temp_min": daily["temperature_2m_min"][i],
                "precipitation": daily["precipitation_sum"][i],
                "precipitation_probability": daily["precipitation_probability_max"][i],
                "weather_code": daily["weather_code"][i],
                "wind_speed_max": daily["wind_speed_10m_max"][i],
            })
        
        return {
            "forecast_days": forecast_days,
            "timezone": data.get("timezone", "UTC"),
        }
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()


def interpret_weather_code(code: int) -> str:
    """Convert WMO weather code to human-readable description.
    
    Args:
        code: WMO weather code
        
    Returns:
        Weather condition description
    """
    weather_codes = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    return weather_codes.get(code, f"Unknown (code: {code})")