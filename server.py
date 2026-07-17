"""
Real-time Screen Capture MCP Server
Uses mss for fast screen capture, provides continuous frame streaming.
"""

import io
import base64
import threading
import time
import tempfile
import os
from pathlib import Path

import mss
import mss.tools
from PIL import Image
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("screen-capture", dependencies=["mss", "Pillow"])

# Global state
_capture_thread = None
_capture_running = False
_latest_frame = None
_frame_lock = threading.Lock()
_capture_fps = 5  # default FPS
_capture_monitor = 0  # 0 = all monitors
_stats = {
    "frames_captured": 0,
    "start_time": None,
    "last_frame_time": None,
    "resolution": None,
}


def _capture_loop():
    """Background thread that continuously captures the screen."""
    global _latest_frame, _capture_running, _stats

    with mss.mss() as sct:
        monitor = sct.monitors[_capture_monitor]
        _stats["resolution"] = f"{monitor['width']}x{monitor['height']}"
        _stats["start_time"] = time.time()
        _stats["frames_captured"] = 0

        while _capture_running:
            try:
                shot = sct.grab(monitor)
                # Convert to PIL Image
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")

                # Convert to PNG bytes
                buf = io.BytesIO()
                img.save(buf, format="PNG", optimize=False)
                png_bytes = buf.getvalue()

                with _frame_lock:
                    _latest_frame = png_bytes
                    _stats["frames_captured"] += 1
                    _stats["last_frame_time"] = time.time()

                # FPS control
                time.sleep(1.0 / _capture_fps)

            except Exception as e:
                print(f"Capture error: {e}", flush=True)
                time.sleep(0.1)

    _capture_running = False


@mcp.tool()
def start_capture(fps: int = 5, monitor: int = 0) -> str:
    """
    Start continuous screen capture in the background.

    Args:
        fps: Frames per second (1-30, default 5). Higher = more CPU usage.
        monitor: Monitor index (0=all, 1=primary, 2=secondary, etc.)

    Returns:
        Status message with capture info.
    """
    global _capture_thread, _capture_running, _capture_fps, _capture_monitor

    if _capture_running:
        return f"Capture already running at {_capture_fps} FPS. Use stop_capture first to change settings."

    _capture_fps = max(1, min(30, fps))
    _capture_monitor = monitor
    _capture_running = True

    _capture_thread = threading.Thread(target=_capture_loop, daemon=True)
    _capture_thread.start()

    # Wait briefly for first frame
    time.sleep(0.3)

    with _frame_lock:
        has_frame = _latest_frame is not None

    return f"Capture started: {_capture_fps} FPS, monitor={monitor}. First frame {'ready' if has_frame else 'pending'}."


@mcp.tool()
def stop_capture() -> str:
    """
    Stop the continuous screen capture.

    Returns:
        Statistics about the capture session.
    """
    global _capture_running

    if not _capture_running:
        return "No capture running."

    _capture_running = False
    if _capture_thread:
        _capture_thread.join(timeout=2)

    elapsed = time.time() - _stats["start_time"] if _stats["start_time"] else 0
    result = (
        f"Capture stopped. "
        f"Duration: {elapsed:.1f}s, "
        f"Frames: {_stats['frames_captured']}, "
        f"Resolution: {_stats['resolution']}"
    )
    return result


@mcp.tool()
def get_frame(quality: str = "high") -> str:
    """
    Get the latest captured screen frame.

    Args:
        quality: 'high' (PNG, full quality), 'medium' (JPEG 85%), 'low' (JPEG 50%, smaller)

    Returns:
        Base64 encoded image data with metadata.
    """
    with _frame_lock:
        if _latest_frame is None:
            return "No frame available. Start capture first with start_capture()."

        frame_data = _latest_frame

    if quality == "high":
        # Return as-is (PNG)
        b64 = base64.b64encode(frame_data).decode("ascii")
        return f"data:image/png;base64,{b64}"

    # Convert to JPEG for medium/low quality
    img = Image.open(io.BytesIO(frame_data))
    buf = io.BytesIO()
    q = 85 if quality == "medium" else 50
    img.save(buf, format="JPEG", quality=q, optimize=True)
    jpg_bytes = buf.getvalue()
    b64 = base64.b64encode(jpg_bytes).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


@mcp.tool()
def save_frame(path: str = "") -> str:
    """
    Save the latest frame to a file.

    Args:
        path: File path to save to. If empty, saves to temp directory with timestamp.

    Returns:
        The file path where the frame was saved.
    """
    with _frame_lock:
        if _latest_frame is None:
            return "No frame available. Start capture first."
        frame_data = _latest_frame

    if not path:
        ts = time.strftime("%Y%m%d_%H%M%S")
        path = os.path.join(tempfile.gettempdir(), f"screen_capture_{ts}.png")

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(frame_data)

    return f"Frame saved to: {path}"


@mcp.tool()
def get_screen_info() -> str:
    """
    Get information about available screens and capture status.

    Returns:
        Screen resolution list and current capture state.
    """
    with mss.mss() as sct:
        monitors = []
        for i, m in enumerate(sct.monitors):
            monitors.append({
                "index": i,
                "name": f"Monitor {i}" if i > 0 else "All Monitors",
                "width": m["width"],
                "height": m["height"],
                "top": m["top"],
                "left": m["left"],
            })

    status = "running" if _capture_running else "stopped"
    info = {
        "monitors": monitors,
        "capture_status": status,
        "capture_fps": _capture_fps if _capture_running else None,
        "frames_captured": _stats["frames_captured"],
        "resolution": _stats["resolution"],
    }

    import json
    return json.dumps(info, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
