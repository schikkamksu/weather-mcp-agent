# Deployment Issues and Fixes

## Issues Found

### 1. Missing Transport Parameter in mcp.run() ✅ FIXED

**Problem:** The `mcp.run()` call was missing the `transport` parameter, causing the app to crash on startup.

**Original (Incorrect):**
```python
mcp.run(host=host, port=port)  # ❌ Missing transport parameter
```

**Error:**
```
Error: app crashed unexpectedly
```

**Fixed:**
```python
mcp.run(transport="http", host=host, port=port)  # ✅ Correct
```

**Explanation:** FastMCP's `run()` method requires a `transport` parameter to specify the protocol. Valid options are:
- `"http"` - HTTP server (what we need for Databricks Apps)
- `"stdio"` - Standard input/output (default MCP mode)
- `"sse"` - Server-Sent Events
- `"streamable-http"` - Streamable HTTP

---

### 2. Invalid app.yaml Syntax ✅ FIXED

**Problem:** The `app.yaml` file had an invalid `packages:` field.

**Original (Incorrect):**
```yaml
command:
  - "python"
  - "weather_mcp_server.py"

packages:  # ❌ Invalid field
  - fastmcp>=0.2.0
  - httpx>=0.27.0

env:
  - name: DATABRICKS_APP_PORT
    value: "8000"
```

**Fixed:**
```yaml
command:
  - "python"
  - "weather_mcp_server.py"

env:
  - name: DATABRICKS_APP_PORT
    value: "8000"
  - name: DATABRICKS_APP_HOST
    value: "0.0.0.0"

# Dependencies installed from requirements.txt automatically
```

**Explanation:** Databricks Apps automatically install dependencies from `requirements.txt` if present in the directory. The `packages:` field is not a valid configuration option.

---

### 3. Missing typing_extensions Dependency ✅ FIXED

**Problem:** The `fastmcp` library depends on `pydantic` which requires `typing_extensions>=4.12.0` with the `Sentinel` type, but the Databricks runtime has an older version.

**Error:**
```
ImportError: cannot import name 'Sentinel' from 'typing_extensions'
```

**Fixed:** Added `typing_extensions>=4.12.0` to `requirements.txt`

**Updated requirements.txt:**
```
typing_extensions>=4.12.0
fastmcp>=0.2.0
httpx>=0.27.0
```

---

## How to Redeploy

### Option 1: Deploy as New Databricks App

If this hasn't been deployed yet, create a new Databricks App:

```bash
# Navigate to the weather-mcp-agent directory in Databricks
cd /Workspace/Users/<your-email>/weather-mcp-agent

# The app.yaml and requirements.txt are now fixed
# Deploy using the Databricks Apps UI or CLI
```

### Option 2: Update Existing App (if already created)

If you already have an app created from this folder:

```bash
# Using Databricks CLI
databricks apps deploy <app-name> \
  --source-code-path /Workspace/Users/<your-email>/weather-mcp-agent
```

Or use the Databricks Apps UI:
1. Go to your app in the Databricks Apps console
2. Click "Deploy" or "Update"
3. The new configuration will be picked up

---

## Verification Steps

After deployment, verify the app is working:

### 1. Check App Status

```bash
databricks apps get <app-name> --output json
```

Look for:
- `"state": "RUNNING"` in `app_status`
- `"state": "SUCCEEDED"` in `active_deployment.status`

### 2. Check App Logs

```bash
databricks apps logs <app-name> --tail-lines 50
```

You should see:
```
Starting Weather MCP Server...
Request received - Host: ...
Server initialized and ready to accept requests
Starting server on 0.0.0.0:8000
```

### 3. Test the App

Once running, the app URL will be available in the output of `databricks apps get <app-name>`.

Look for the `url` field, something like:
```
https://<app-name>-<id>.aws.databricksapps.com
```

---

## Current Status

✅ **Fixed Issues:**
1. Added `transport="http"` parameter to `mcp.run()` call
2. Invalid `packages:` field removed from app.yaml
3. Added `typing_extensions>=4.12.0` to requirements.txt
4. Added `DATABRICKS_APP_HOST=0.0.0.0` environment variable

⏳ **Next Steps:**
1. Deploy or redeploy the app using the fixed configuration
2. Monitor logs for any runtime errors
3. Test the MCP server endpoints once running

---

## Additional Notes

### Server Configuration

The server is configured to:
- Listen on `0.0.0.0:8000` (all interfaces, port 8000)
- Read host/port from environment variables:
  - `DATABRICKS_APP_HOST` (default: 0.0.0.0)
  - `DATABRICKS_APP_PORT` (default: 8000)

### MCP Server Architecture

Note: FastMCP is designed for the Model Context Protocol which typically runs over stdio. If you encounter issues with HTTP serving, you may need to:

1. Check FastMCP documentation for HTTP server support
2. Consider wrapping the MCP server with a proper HTTP framework (Flask, FastAPI)
3. Or use MCP over stdio/SSE as intended

---

## Troubleshooting Common Issues

### App State is FAILED

Check the logs:
```bash
databricks apps logs <app-name> --tail-lines 100
```

Common causes:
- Import errors (dependency issues)
- Runtime errors in the server code
- Port binding issues

### Cannot Access App URL

1. Verify app state is RUNNING
2. Check firewall/network settings
3. Verify the URL is correct from `databricks apps get <app-name>`

### Logs Show Import Errors

If you still see typing_extensions errors:
1. Ensure `requirements.txt` has `typing_extensions>=4.12.0` at the top
2. Redeploy the app completely (don't just restart)
3. Check that requirements.txt is in the same directory as app.yaml

---

## Files Modified

1. **weather_mcp_server.py** - Added `transport="http"` parameter to `mcp.run()` call (line 379)
2. **app.yaml** - Removed invalid `packages:` field, added `DATABRICKS_APP_HOST` env var
3. **requirements.txt** - Added `typing_extensions>=4.12.0`

No changes needed to:
- weather_broker.py
- Other source files