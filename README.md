# Weather MCP Server

A Model Context Protocol (MCP) server that provides weather data and predictions using the Open-Meteo API.

## Features

* **Current Weather** - Get real-time weather conditions for any location
* **Weather Forecast** - 7-day detailed forecast with temperatures, precipitation, and wind
* **Weather Predictions** - Analyze trends and provide natural language predictions
* **Smart Recommendations** - Personalized advice based on weather conditions

## Architecture

The project follows a clean separation of concerns:

* `weather_broker.py` - Adapter module that handles all HTTP/API interactions with Open-Meteo
* `weather_mcp_server.py` - FastMCP server that exposes weather capabilities as MCP tools
* `app.yaml` - Databricks App configuration for deployment
* Clean data flow: API → Broker → Dictionaries → MCP Tools → Formatted responses

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Running the Server

#### Local Development

```bash
python weather_mcp_server.py
```

#### Databricks App Deployment

```bash
# Deploy as a Databricks App
databricks apps deploy weather-mcp-server \
  --source-code-path /Workspace/Users/<your-email>/weather-mcp-agent

# Check app status
databricks apps get weather-mcp-server

```

### Available Tools

#### 1. get_current_weather(location: str)
Get current weather conditions for a location.

```python
get_current_weather("San Francisco")
```

#### 2. get_forecast(location: str, days: int = 7)
Get weather forecast for up to 16 days.

```python
get_forecast("London, UK", days=5)
```

#### 3. predict_weather_trend(location: str)
Analyze weather trends and provide predictions.

```python
predict_weather_trend("Tokyo")
```

#### 4. get_weather_recommendation(location: str)
Get personalized recommendations based on current and upcoming weather.

```python
get_weather_recommendation("New York")
```

## Data Source

Weather data is provided by [Open-Meteo](https://open-meteo.com/), a free weather API that requires no authentication.

## Example Outputs

### Current Weather
```
Current weather in San Francisco, United States:

Condition: Partly cloudy
Temperature: 18°C (feels like 17°C)
Humidity: 65%
Wind: 15 km/h from 270°
Precipitation: 0 mm
```

### Weather Prediction
```
Weather Analysis for London, United Kingdom:

Current Conditions: Overcast at 12°C

7-Day Outlook:
The weather is cooling down over the next week, with temperatures averaging 10.5°C.
You can expect frequent rain, with total precipitation around 45.2 mm.
```

### Recommendations
```
Weather Recommendations for Tokyo, Japan:

🧥 It's quite cold. A jacket and warm clothing recommended.
☔ High chance of rain in the next few days. Keep an umbrella handy!
✨ Great conditions for outdoor activities!
```

## Technical Details

* Uses FastMCP for MCP server implementation
* HTTP requests handled via httpx with 30-second timeout
* Geocoding resolves location names to coordinates
* WMO weather codes interpreted to human-readable conditions
* Temperature in Celsius, wind speed in km/h
* Supports any location worldwide
* Request middleware with context tracking (host, port, user identity)
* Deployable as a Databricks App

## Error Handling

The server gracefully handles:
* Invalid location names
* API connection issues
* Invalid parameter ranges
* Missing data

## Project Structure

```
weather-mcp-agent/
├── weather_mcp_server.py   # Main FastMCP server
├── weather_broker.py        # Weather API adapter
├── app.yaml                 # Databricks App configuration
├── requirements.txt         # Python dependencies
├── setup_secrets.py         # Secret management helper
├── DEPLOYMENT_FIX.md        # Deployment troubleshooting
└── README.md                # This file
```

## Configuration

### Environment Variables

* `DATABRICKS_APP_PORT` - Server port (default: 8000)
* `DATABRICKS_APP_HOST` - Server host (default: 0.0.0.0)

### Secrets Management

Use `setup_secrets.py` to securely store credentials (lakebase url) in Databricks Secrets instead of hardcoding them in your configuration files.

## Dependencies

* `fastmcp>=0.2.0` - FastMCP server framework
* `httpx>=0.27.0` - HTTP client for API requests
* `typing_extensions>=4.12.0` - Type hints support

## Development Notes

* The server runs on host `0.0.0.0` and port `8000` by default
* FastMCP uses stdio transport for Model Context Protocol communication
* All weather data comes from the free Open-Meteo API (no API key required)
* Request middleware captures context using Python's `contextvars` for thread-safe operation

## Troubleshooting

If you encounter deployment issues, see [DEPLOYMENT_FIX.md](DEPLOYMENT_FIX.md) for common problems and solutions.

## License

MIT License