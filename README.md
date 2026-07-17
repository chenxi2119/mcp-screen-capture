# Screen Capture MCP Server

Real-time screen capture MCP server for MiMoCode. Uses `mss` for fast screen capture, provides continuous frame streaming via MCP protocol.

## Features

- **Continuous capture**: Background thread captures screen at configurable FPS (1-30)
- **Multiple quality levels**: High (PNG), Medium (JPEG 85%), Low (JPEG 50%)
- **Multi-monitor support**: Capture all monitors or specific ones
- **Frame saving**: Save captured frames to files
- **Screen info**: Get monitor resolution and capture status

## Tools

| Tool | Description |
|------|-------------|
| `start_capture` | Start continuous screen capture (configurable FPS, monitor) |
| `stop_capture` | Stop capture and return statistics |
| `get_frame` | Get latest frame as base64 image |
| `save_frame` | Save latest frame to file |
| `get_screen_info` | Get monitor info and capture status |

## Installation

### 1. Install dependencies

```bash
pip install mss Pillow mcp[fastmcp] -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com
```

Or on systems with direct PyPI access:

```bash
pip install mss Pillow mcp[fastmcp]
```

### 2. Configure MiMoCode

Add the following to your `.mimocode/mimocode.json` in the `mcp` section:

```json
"screen-capture": {
  "type": "local",
  "command": ["python", "C:/path/to/mcp_screen_capture/server.py"],
  "enabled": true,
  "timeout": 30000
}
```

### 3. Restart MiMoCode

The screen-capture MCP server should now appear as "Connected" in the MCP panel.

## Usage

Once connected, you can use the screen capture tools:

```
# Start capture at 5 FPS
screen-capture_start_capture(fps=5)

# Get latest frame
screen-capture_get_frame(quality="high")

# Save frame to file
screen-capture_save_frame(path="screenshot.png")

# Stop capture
screen-capture_stop_capture()
```

## Requirements

- Python 3.10+
- MiMoCode

## License

MIT
