"""Single-server synthetic hackathon showcase. Never use for real exams."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import monotonic
import os

from fastapi.responses import HTMLResponse
from backend.api.integrated_demo import build_demo


def create_app():
    seconds = int(os.getenv("GHOST_PANEL_COUNTDOWN", "180"))
    if not 30 <= seconds <= 600:
        raise ValueError("Panel countdown must be 30-600 seconds")
    anchor = [datetime.now(timezone.utc), monotonic()]

    def clock():
        return anchor[0] + timedelta(seconds=monotonic() - anchor[1])

    def advance_to_assignment(release_at):
        target = release_at - timedelta(seconds=seconds)
        anchor[:] = [max(clock(), target), monotonic()]

    app, credentials, release_at = build_demo(
        release_seconds=3600,
        clock=clock,
        phoenix_demo=True,
        advance_to_assignment=advance_to_assignment,
    )

    @app.get("/panel", include_in_schema=False)
    def panel():
        html = Path(__file__).with_name("panel_demo.html").read_text(encoding="utf-8")
        return HTMLResponse(html, headers={"Cache-Control": "no-store"})

    @app.get("/panel/demo-info", include_in_schema=False)
    def info():
        return {
            "mode": "SYNTHETIC_STARTUP",
            "seconds_remaining": max(0, int((release_at - clock()).total_seconds() + 0.999)),
            "time_reached": clock() >= release_at,
            "clock": "Simulated monotonic clock",
            "live_recovery_supported": False,
        }

    print("\nGHOST PAPER PANEL: http://127.0.0.1:8003/panel", flush=True)
    print("SYNTHETIC ONLY. Keep the following temporary credentials private:", flush=True)
    for name in ("authority", "auditor", "admin001", "admin002"):
        print(f"{name}: {credentials[name]}", flush=True)
    print("Open the panel in your browser after startup completes.", flush=True)
    return app
