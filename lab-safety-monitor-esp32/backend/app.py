from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "lab_safety.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"

DEFAULT_SETTINGS = {
    "temperature_limit": 35.0,
    "humidity_limit": 80.0,
    "smoke_warning": 1500.0,
    "smoke_danger": 2200.0,
    "current_low": 0.05,
    "current_high": 1.2,
    "offline_seconds": 10.0,
    "rated_voltage": 12.0,
}

app = Flask(__name__)


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(sensor_data)").fetchall()
        }
        if "fan_status" not in columns:
            conn.execute("ALTER TABLE sensor_data ADD COLUMN fan_status TEXT DEFAULT 'stopped'")
        for key, value in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def normalize_fan_status(
    incoming_status: str | None,
    relay: int,
    current: float,
    settings: dict[str, float],
) -> str:
    allowed = {"running", "stopped", "abnormal_stop", "unexpected_current", "not_connected"}
    status = (incoming_status or "").strip().lower()
    if status in allowed:
        return status
    return evaluate_fan_status(relay, current, settings)


def get_settings(conn: sqlite3.Connection | None = None) -> dict[str, float]:
    owns_connection = conn is None
    conn = conn or db()
    try:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        settings = DEFAULT_SETTINGS.copy()
        for row in rows:
            settings[row["key"]] = float(row["value"])
        return settings
    finally:
        if owns_connection:
            conn.close()


def cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response


@app.after_request
def add_cors_headers(response):
    return cors(response)


@app.route("/")
def index():
    host = request.host.split(":")[0]
    dashboard_url = f"http://{host}:5175/"
    return f"""
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>LabGuard ESP32 Backend</title>
  <style>
    body {{ margin: 0; font-family: "Microsoft YaHei", sans-serif; background: #f4f7f6; color: #15201d; }}
    main {{ max-width: 760px; margin: 10vh auto; padding: 32px; background: #fff; border: 1px solid #d8e2df; border-radius: 8px; }}
    h1 {{ margin: 0 0 12px; font-size: 28px; }}
    p {{ line-height: 1.7; }}
    a {{ display: inline-block; margin: 8px 12px 8px 0; color: #0b6b57; font-weight: 700; }}
    code {{ background: #edf3f1; padding: 2px 6px; border-radius: 4px; }}
  </style>
</head>
<body>
  <main>
    <h1>LabGuard ESP32 后端已启动</h1>
    <p>当前页面是 Flask 后端入口。看板页面运行在前端服务端口，请打开 <code>{dashboard_url}</code>。</p>
    <a href="{dashboard_url}">打开前端看板</a>
    <a href="/api/health">查看后端健康状态</a>
    <a href="/api/latest">查看最新采样</a>
  </main>
</body>
</html>
"""


@app.route("/api/health")
def health():
    init_db()
    with db() as conn:
        data_count = conn.execute("SELECT COUNT(*) AS count FROM sensor_data").fetchone()["count"]
        alarm_count = conn.execute("SELECT COUNT(*) AS count FROM alarm_records").fetchone()["count"]
        command_count = conn.execute("SELECT COUNT(*) AS count FROM device_commands").fetchone()["count"]
        settings = get_settings(conn)
    return jsonify(
        {
            "ok": True,
            "database": str(DB_PATH),
            "sensor_data_count": data_count,
            "alarm_records_count": alarm_count,
            "device_commands_count": command_count,
            "settings": settings,
        }
    )


@app.route("/api/upload", methods=["POST", "OPTIONS"])
def upload():
    if request.method == "OPTIONS":
        return "", 204

    init_db()
    data = request.get_json(force=True)
    device_id = data.get("device_id", "lab-node-01")
    temperature = float(data.get("temperature", 0))
    humidity = float(data.get("humidity", 0))
    smoke = int(data.get("smoke", 0))
    current = float(data.get("current", 0))
    relay = 1 if data.get("relay", True) else 0

    with db() as conn:
        settings = get_settings(conn)
        voltage = float(data.get("voltage", settings["rated_voltage"] if relay else 0.0))
        power = round(voltage * current, 2)
        fan_status = normalize_fan_status(data.get("fan_status"), relay, current, settings)
        alarms = evaluate_alarms(
            device_id,
            temperature,
            humidity,
            smoke,
            current,
            relay,
            settings,
            fan_status,
        )
        alarm = 1 if alarms else 0

        conn.execute(
            """
            INSERT INTO sensor_data
              (device_id, temperature, humidity, smoke, current, voltage, power, relay, alarm, fan_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (device_id, temperature, humidity, smoke, current, voltage, power, relay, alarm, fan_status),
        )
        for alarm_type, alarm_level, alarm_message in alarms:
            conn.execute(
                """
                INSERT INTO alarm_records (device_id, alarm_type, alarm_level, alarm_message)
                VALUES (?, ?, ?, ?)
                """,
                (device_id, alarm_type, alarm_level, alarm_message),
            )

    return jsonify({"ok": True, "alarm": bool(alarm), "fan_status": fan_status, "alarms": alarms})


@app.route("/api/latest")
def latest():
    init_db()
    with db() as conn:
        row = conn.execute("SELECT * FROM sensor_data ORDER BY id DESC LIMIT 1").fetchone()
        settings = get_settings(conn)
    sample = row_to_dict(row)
    if sample is None:
        sample = empty_sample(settings)
    sample["device_online"] = is_online(sample, settings)
    sample["fan_status"] = sample.get("fan_status") or evaluate_fan_status(
        int(sample.get("relay", 0)),
        float(sample.get("current", 0)),
        settings,
    )
    return jsonify(sample)


@app.route("/api/history")
def history():
    init_db()
    limit = int(request.args.get("limit", 50))
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM sensor_data ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return jsonify([row_to_dict(row) for row in reversed(rows)])


@app.route("/api/alarms")
def alarms():
    init_db()
    limit = int(request.args.get("limit", 20))
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM alarm_records ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return jsonify([row_to_dict(row) for row in rows])


@app.route("/api/control", methods=["POST", "OPTIONS"])
def control():
    if request.method == "OPTIONS":
        return "", 204

    init_db()
    data = request.get_json(force=True)
    device_id = data.get("device_id", "lab-node-01")
    command = str(data.get("command", "ON")).upper()
    if command not in {"ON", "OFF"}:
        return jsonify({"ok": False, "error": "command must be ON or OFF"}), 400

    with db() as conn:
        conn.execute(
            "UPDATE device_commands SET executed = 1 WHERE device_id = ? AND executed = 0",
            (device_id,),
        )
        conn.execute(
            "INSERT INTO device_commands (device_id, command, executed) VALUES (?, ?, 0)",
            (device_id, command),
        )
    return jsonify({"ok": True, "command": command})


@app.route("/api/command")
def command():
    init_db()
    device_id = request.args.get("device_id", "lab-node-01")
    with db() as conn:
        row = conn.execute(
            """
            SELECT * FROM device_commands
            WHERE device_id = ? AND executed = 0
            ORDER BY id ASC LIMIT 1
            """,
            (device_id,),
        ).fetchone()
        if row:
            conn.execute("UPDATE device_commands SET executed = 1 WHERE id = ?", (row["id"],))
            return jsonify({"command": row["command"]})
    return jsonify({"command": "NONE"})


@app.route("/api/settings", methods=["GET", "POST", "OPTIONS"])
def settings():
    if request.method == "OPTIONS":
        return "", 204

    init_db()
    if request.method == "GET":
        return jsonify(get_settings())

    payload = request.get_json(force=True)
    allowed = set(DEFAULT_SETTINGS)
    updates = {key: float(value) for key, value in payload.items() if key in allowed}
    if not updates:
        return jsonify({"ok": False, "error": "no valid setting keys"}), 400

    with db() as conn:
        for key, value in updates.items():
            conn.execute(
                """
                INSERT INTO settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )
        next_settings = get_settings(conn)
    return jsonify({"ok": True, "settings": next_settings})


@app.route("/api/status")
def status():
    init_db()
    with db() as conn:
        row = conn.execute("SELECT * FROM sensor_data ORDER BY id DESC LIMIT 1").fetchone()
        settings = get_settings(conn)
    sample = row_to_dict(row) or empty_sample(settings)
    return jsonify(
        {
            "device_id": sample.get("device_id", "lab-node-01"),
            "online": is_online(sample, settings),
            "last_seen": sample.get("created_at"),
            "fan_status": sample.get("fan_status") or evaluate_fan_status(
                int(sample.get("relay", 0)),
                float(sample.get("current", 0)),
                settings,
            ),
        }
    )


@app.route("/api/stats")
def stats():
    init_db()
    with db() as conn:
        rows = conn.execute("SELECT * FROM sensor_data ORDER BY created_at ASC, id ASC").fetchall()
    samples = [row_to_dict(row) for row in rows]
    return jsonify(
        {
            "total": compute_energy(samples),
            "today": compute_energy(samples, today_only=True),
        }
    )


def empty_sample(settings: dict[str, float]) -> dict[str, Any]:
    return {
        "device_id": "lab-node-01",
        "temperature": 0,
        "humidity": 0,
        "smoke": 0,
        "current": 0,
        "voltage": settings["rated_voltage"],
        "power": 0,
        "relay": 0,
        "alarm": 0,
        "fan_status": "stopped",
        "created_at": None,
    }


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value[:19], fmt)
        except ValueError:
            pass
    return None


def is_online(sample: dict[str, Any], settings: dict[str, float]) -> bool:
    created_at = parse_time(sample.get("created_at"))
    if created_at is None:
        return False
    return datetime.utcnow() - created_at <= timedelta(seconds=settings["offline_seconds"])


def evaluate_fan_status(relay: int, current: float, settings: dict[str, float]) -> str:
    if relay and current >= settings["current_low"]:
        return "running"
    if relay and current < settings["current_low"]:
        return "abnormal_stop"
    if not relay and current >= settings["current_low"]:
        return "unexpected_current"
    return "stopped"


def evaluate_alarms(
    device_id: str,
    temperature: float,
    humidity: float,
    smoke: int,
    current: float,
    relay: int,
    settings: dict[str, float],
    fan_status: str | None = None,
) -> list[tuple[str, str, str]]:
    alarms: list[tuple[str, str, str]] = []
    if temperature > settings["temperature_limit"]:
        alarms.append(("temperature", "danger", f"{device_id} temperature is too high"))
    if humidity > settings["humidity_limit"]:
        alarms.append(("humidity", "warning", f"{device_id} humidity is too high"))
    if smoke > settings["smoke_danger"]:
        alarms.append(("smoke", "danger", f"{device_id} smoke value is dangerous"))
    elif smoke > settings["smoke_warning"]:
        alarms.append(("smoke", "warning", f"{device_id} smoke value is elevated"))
    if fan_status != "not_connected" and current > settings["current_high"]:
        alarms.append(("current", "danger", f"{device_id} current is too high"))

    fan_status = fan_status or evaluate_fan_status(relay, current, settings)
    if fan_status == "abnormal_stop":
        alarms.append(("device", "warning", f"{device_id} relay is on but fan current is near zero"))
    elif fan_status == "unexpected_current":
        alarms.append(("device", "danger", f"{device_id} relay is off but current is detected"))
    return alarms


def compute_energy(samples: list[dict[str, Any]], today_only: bool = False) -> dict[str, float]:
    if today_only:
        today = datetime.utcnow().date()
        samples = [s for s in samples if (parse_time(s.get("created_at")) or datetime.min).date() == today]

    wh = 0.0
    run_seconds = 0.0
    previous_time: datetime | None = None
    previous_power = 0.0
    previous_relay = 0

    for sample in samples:
        current_time = parse_time(sample.get("created_at"))
        if current_time is None:
            continue
        if previous_time is not None:
            seconds = max(0.0, min((current_time - previous_time).total_seconds(), 10.0))
            wh += previous_power * seconds / 3600.0
            if previous_relay:
                run_seconds += seconds
        previous_time = current_time
        previous_power = float(sample.get("power") or 0)
        previous_relay = int(sample.get("relay") or 0)

    return {
        "energy_wh": round(wh, 4),
        "energy_kwh": round(wh / 1000.0, 6),
        "run_minutes": round(run_seconds / 60.0, 2),
    }


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
