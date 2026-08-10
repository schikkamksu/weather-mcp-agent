"""Weather MCP Server using FastMCP.

Provides weather data capabilities through the Model Context Protocol.
"""

from fastmcp import FastMCP
from weather_broker import WeatherBroker, interpret_weather_code
import json
import logging
from typing import Optional
from contextvars import ContextVar
from functools import wraps

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Context variables for request tracking
request_context: ContextVar[dict] = ContextVar('request_context', default={})

# Initialize FastMCP server
mcp = FastMCP("weather-server")

# Initialize weather broker
broker = WeatherBroker()


class RequestMiddleware:
    """Middleware to capture and track request context."""
    
    @staticmethod
    def capture_request_info(headers: Optional[dict] = None) -> dict:
        """Capture request information from headers.
        
        Args:
            headers: HTTP request headers
            
        Returns:
            Dictionary with captured request context
        """
        context = {
            "timestamp": None,
            "host": None,
            "port": None,
            "user_agent": None,
            "user_identity": None,
            "forwarded_for": None,
            "request_id": None,
        }
        
        if headers:
            # Extract host and port
            host_header = headers.get('host', headers.get('Host', ''))
            if host_header:
                if ':' in host_header:
                    context['host'], port_str = host_header.rsplit(':', 1)
                    context['port'] = int(port_str) if port_str.isdigit() else None
                else:
                    context['host'] = host_header
                    # Default ports based on scheme
                    context['port'] = 443 if headers.get('x-forwarded-proto') == 'https' else 80
            
            # Extract user identity information
            context['user_identity'] = (
                headers.get('x-forwarded-user') or
                headers.get('x-authenticated-user') or
                headers.get('remote-user') or
                headers.get('x-user-id')
            )
            
            # Extract other useful headers
            context['user_agent'] = headers.get('user-agent', headers.get('User-Agent'))
            context['forwarded_for'] = headers.get('x-forwarded-for', headers.get('X-Forwarded-For'))
            context['request_id'] = headers.get('x-request-id', headers.get('X-Request-Id'))
            
        import datetime
        context['timestamp'] = datetime.datetime.utcnow().isoformat()
        
        return context
    
    @staticmethod
    def log_request(context: dict):
        """Log the request context.
        
        Args:
            context: Request context dictionary
        """
        logger.info(
            f"Request received - Host: {context.get('host')}:{context.get('port')}, "
            f"User: {context.get('user_identity', 'anonymous')}, "
            f"RequestID: {context.get('request_id', 'N/A')}"
        )
    
    @staticmethod
    def set_context(headers: Optional[dict] = None):
        """Set request context from headers.
        
        Args:
            headers: HTTP request headers
        """
        context = RequestMiddleware.capture_request_info(headers)
        request_context.set(context)
        RequestMiddleware.log_request(context)
        return context


def with_request_context(func):
    """Decorator to capture request context for tool functions.
    
    Args:
        func: The tool function to wrap
        
    Returns:
        Wrapped function with request context capture
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        context = request_context.get()
        logger.info(f"Executing {func.__name__} - Context: {context}")
        try:
            result = func(*args, **kwargs)
            logger.info(f"Completed {func.__name__} successfully")
            return result
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
            raise
    return wrapper


@mcp.tool()
@with_request_context
def get_current_weather(location: str) -> str:
    """Get current weather conditions for a location.
    
    Args:
        location: City name or location (e.g., "San Francisco", "London, UK")
    
    Returns:
        Current weather information as formatted text
    """
    try:
        # Geocode location
        geo = broker.geocode(location)
        
        # Get current weather
        weather = broker.get_current_weather(geo["latitude"], geo["longitude"])
        
        # Format response
        condition = interpret_weather_code(weather["weather_code"])
        
        result = f"""Current weather in {geo['name']}, {geo['country']}:

Condition: {condition}
Temperature: {weather['temperature']}°C (feels like {weather['feels_like']}°C)
Humidity: {weather['humidity']}%
Wind: {weather['wind_speed']} km/h from {weather['wind_direction']}°
Precipitation: {weather['precipitation']} mm

Last updated: {weather['time']}"""
        
        return result
        
    except ValueError as e:
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Failed to fetch weather data: {str(e)}"


@mcp.tool()
@with_request_context
def get_forecast(location: str, days: int = 7) -> str:
    """Get weather forecast for a location.
    
    Args:
        location: City name or location (e.g., "San Francisco", "London, UK")
        days: Number of forecast days (1-16, default 7)
    
    Returns:
        Weather forecast as formatted text
    """
    try:
        # Validate days
        if days < 1 or days > 16:
            return "Error: Days must be between 1 and 16"
        
        # Geocode location
        geo = broker.geocode(location)
        
        # Get forecast
        forecast = broker.get_forecast(geo["latitude"], geo["longitude"], days)
        
        # Format response
        result = [f"Weather forecast for {geo['name']}, {geo['country']}:\n"]
        
        for day in forecast["forecast_days"]:
            condition = interpret_weather_code(day["weather_code"])
            result.append(
                f"{day['date']}: {condition}\n"
                f"  Temp: {day['temp_min']}°C - {day['temp_max']}°C\n"
                f"  Precipitation: {day['precipitation']} mm ({day['precipitation_probability']}% chance)\n"
                f"  Max wind: {day['wind_speed_max']} km/h\n"
            )
        
        return "\n".join(result)
        
    except ValueError as e:
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Failed to fetch forecast: {str(e)}"


@mcp.tool()
@with_request_context
def predict_weather_trend(location: str) -> str:
    """Analyze weather trends and provide a simple prediction.
    
    Args:
        location: City name or location (e.g., "San Francisco", "London, UK")
    
    Returns:
        Natural language prediction and analysis
    """
    try:
        # Get location and forecast data
        geo = broker.geocode(location)
        current = broker.get_current_weather(geo["latitude"], geo["longitude"])
        forecast = broker.get_forecast(geo["latitude"], geo["longitude"], days=7)
        
        # Analyze trends
        temps = [day["temp_max"] for day in forecast["forecast_days"]]
        precip = [day["precipitation"] for day in forecast["forecast_days"]]
        precip_prob = [day["precipitation_probability"] for day in forecast["forecast_days"]]
        
        avg_temp = sum(temps) / len(temps)
        total_precip = sum(precip)
        avg_precip_prob = sum(precip_prob) / len(precip_prob)
        
        # Temperature trend
        if temps[-1] > temps[0] + 3:
            temp_trend = "warming up"
        elif temps[-1] < temps[0] - 3:
            temp_trend = "cooling down"
        else:
            temp_trend = "staying relatively stable"
        
        # Rain prediction
        if avg_precip_prob > 60:
            rain_outlook = "expect frequent rain"
        elif avg_precip_prob > 30:
            rain_outlook = "possible occasional rain"
        else:
            rain_outlook = "mostly dry conditions"
        
        current_condition = interpret_weather_code(current["weather_code"])
        
        # Generate natural language prediction
        prediction = f"""Weather Analysis for {geo['name']}, {geo['country']}:

Current Conditions: {current_condition} at {current['temperature']}°C

7-Day Outlook:
The weather is {temp_trend} over the next week, with temperatures averaging {avg_temp:.1f}°C.
You can {rain_outlook}, with total precipitation around {total_precip:.1f} mm.

Temperature Range: {min(temps):.1f}°C to {max(temps):.1f}°C
Rain Probability: {avg_precip_prob:.0f}% average

Trend: {'📈' if temps[-1] > temps[0] else '📉' if temps[-1] < temps[0] else '➡️'} Temperature {temp_trend}
Precipitation: {'🌧️ High' if avg_precip_prob > 60 else '🌦️ Moderate' if avg_precip_prob > 30 else '☀️ Low'}"""
        
        return prediction
        
    except ValueError as e:
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Failed to analyze weather: {str(e)}"


@mcp.tool()
@with_request_context
def get_weather_recommendation(location: str) -> str:
    """Get personalized weather recommendations and advice.
    
    Args:
        location: City name or location (e.g., "San Francisco", "London, UK")
    
    Returns:
        Natural language recommendations based on weather conditions
    """
    try:
        # Get location and weather data
        geo = broker.geocode(location)
        current = broker.get_current_weather(geo["latitude"], geo["longitude"])
        forecast = broker.get_forecast(geo["latitude"], geo["longitude"], days=3)
        
        recommendations = []
        
        # Current temperature advice
        temp = current["temperature"]
        if temp < 0:
            recommendations.append("🧥 Bundle up! It's freezing outside. Wear warm layers and a heavy coat.")
        elif temp < 10:
            recommendations.append("🧥 It's quite cold. A jacket and warm clothing recommended.")
        elif temp < 20:
            recommendations.append("👕 Mild temperature. A light jacket or sweater should be comfortable.")
        elif temp < 30:
            recommendations.append("👕 Pleasant weather! Light clothing will be comfortable.")
        else:
            recommendations.append("☀️ Very hot! Stay hydrated and wear light, breathable clothing.")
        
        # Wind advice
        if current["wind_speed"] > 40:
            recommendations.append("💨 Very windy conditions! Secure loose objects and be cautious outdoors.")
        elif current["wind_speed"] > 25:
            recommendations.append("💨 Moderate winds expected. Hold onto your hat!")
        
        # Precipitation advice
        next_3_days_rain = sum(day["precipitation"] for day in forecast["forecast_days"][:3])
        rain_prob = max(day["precipitation_probability"] for day in forecast["forecast_days"][:3])
        
        if rain_prob > 70:
            recommendations.append("☔ High chance of rain in the next few days. Keep an umbrella handy!")
        elif rain_prob > 40:
            recommendations.append("🌦️ Some rain possible. You might want to carry an umbrella.")
        
        # Activity suggestions
        current_condition = interpret_weather_code(current["weather_code"])
        if "clear" in current_condition.lower() or "mainly clear" in current_condition.lower():
            recommendations.append("✨ Great conditions for outdoor activities!")
        elif "thunder" in current_condition.lower():
            recommendations.append("⚡ Thunderstorms expected. Stay indoors and avoid outdoor activities.")
        elif "snow" in current_condition.lower():
            recommendations.append("❄️ Snowy conditions. Drive carefully and dress warmly.")
        
        recommendations_text = "\n".join(recommendations)
        result = f"""Weather Recommendations for {geo['name']}, {geo['country']}:

Current: {current_condition}, {current['temperature']}°C

{recommendations_text}

💡 General Advice:
- UV protection needed during daytime hours
- Check weather updates regularly for changes
- Plan outdoor activities accordingly"""
        
        return result
        
    except ValueError as e:
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Failed to generate recommendations: {str(e)}"


if __name__ == "__main__":
    # Initialize request middleware
    logger.info("Starting Weather MCP Server...")
    
    # Example: Set initial context (in production, this would be set per request)
    # When running in a Databricks App, the framework will provide actual headers
    import os
    initial_headers = {
        'host': os.getenv('DATABRICKS_APP_HOST', 'localhost'),
        'x-forwarded-proto': 'https',
        'user-agent': 'Weather-MCP-Server/1.0'
    }
    RequestMiddleware.set_context(initial_headers)
    
    logger.info("Server initialized and ready to accept requests")
    
    # Run the MCP server
    host = os.getenv('DATABRICKS_APP_HOST', '0.0.0.0')
    port = int(os.getenv('DATABRICKS_APP_PORT', '8000'))
    logger.info(f"Starting server on {host}:{port}")
    
    # FastMCP requires transport parameter to run as HTTP server
    mcp.run(transport="http", host=host, port=port)