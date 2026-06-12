from __future__ import annotations

import app


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    app.init_db()
    client = app.app.test_client()

    health = client.get("/api/health")
    assert_true(health.status_code == 200, "health endpoint failed")
    assert_true(health.json["ok"] is True, "health payload is not ok")
    assert_true("settings" in health.json, "health should include settings")

    settings = client.get("/api/settings")
    assert_true(settings.status_code == 200, "settings endpoint failed")
    assert_true("temperature_limit" in settings.json, "settings payload missing temperature_limit")

    update_settings = client.post(
        "/api/settings",
        json={"temperature_limit": 35.0, "smoke_warning": 1500, "smoke_danger": 2200},
    )
    assert_true(update_settings.status_code == 200, "settings update failed")
    assert_true(update_settings.json["ok"] is True, "settings update payload is not ok")

    normal_payload = {
        "device_id": "lab-node-01",
        "temperature": 26.5,
        "humidity": 55.0,
        "smoke": 900,
        "current": 0.42,
        "voltage": 12.0,
        "relay": True,
    }
    upload = client.post("/api/upload", json=normal_payload)
    assert_true(upload.status_code == 200, "normal upload failed")
    assert_true(upload.json["ok"] is True, "normal upload payload is not ok")

    latest = client.get("/api/latest")
    assert_true(latest.status_code == 200, "latest endpoint failed")
    assert_true(latest.json["device_id"] == "lab-node-01", "latest device_id mismatch")
    assert_true(abs(float(latest.json["power"]) - 5.04) < 0.01, "power calculation mismatch")
    assert_true(latest.json["fan_status"] == "running", "fan status should be running")

    history = client.get("/api/history?limit=5")
    assert_true(history.status_code == 200, "history endpoint failed")
    assert_true(isinstance(history.json, list), "history payload should be a list")
    assert_true(len(history.json) >= 1, "history should contain uploaded sample")

    alarm_payload = {
        "device_id": "lab-node-01",
        "temperature": 38.0,
        "humidity": 85.0,
        "smoke": 2400,
        "current": 1.5,
        "voltage": 12.0,
        "relay": True,
    }
    alarm_upload = client.post("/api/upload", json=alarm_payload)
    assert_true(alarm_upload.status_code == 200, "alarm upload failed")
    assert_true(alarm_upload.json["alarm"] is True, "alarm upload did not trigger alarm")

    no_power_payload = {
        "device_id": "lab-node-01",
        "temperature": 27.0,
        "humidity": 58.0,
        "smoke": 980,
        "current": 0.0,
        "voltage": 12.0,
        "relay": True,
        "fan_status": "not_connected",
    }
    no_power_upload = client.post("/api/upload", json=no_power_payload)
    assert_true(no_power_upload.status_code == 200, "not_connected upload failed")
    assert_true(no_power_upload.json["fan_status"] == "not_connected", "fan status should keep not_connected")
    assert_true(no_power_upload.json["alarm"] is False, "not_connected upload should not raise false device alarm")

    alarms = client.get("/api/alarms?limit=5")
    assert_true(alarms.status_code == 200, "alarms endpoint failed")
    assert_true(len(alarms.json) >= 1, "alarms should contain alarm records")

    stats = client.get("/api/stats")
    assert_true(stats.status_code == 200, "stats endpoint failed")
    assert_true("today" in stats.json and "total" in stats.json, "stats payload missing sections")

    status = client.get("/api/status")
    assert_true(status.status_code == 200, "status endpoint failed")
    assert_true("online" in status.json, "status payload missing online")

    control = client.post("/api/control", json={"device_id": "lab-node-01", "command": "OFF"})
    assert_true(control.status_code == 200, "control endpoint failed")
    assert_true(control.json["command"] == "OFF", "control command mismatch")

    command = client.get("/api/command?device_id=lab-node-01")
    assert_true(command.status_code == 200, "command endpoint failed")
    assert_true(command.json["command"] == "OFF", "pending command mismatch")

    command_again = client.get("/api/command?device_id=lab-node-01")
    assert_true(command_again.status_code == 200, "second command endpoint failed")
    assert_true(command_again.json["command"] == "NONE", "command should be consumed")

    first_control = client.post("/api/control", json={"device_id": "lab-node-01", "command": "ON"})
    assert_true(first_control.status_code == 200, "first overwrite control failed")
    second_control = client.post("/api/control", json={"device_id": "lab-node-01", "command": "OFF"})
    assert_true(second_control.status_code == 200, "second overwrite control failed")
    latest_command = client.get("/api/command?device_id=lab-node-01")
    assert_true(latest_command.json["command"] == "OFF", "latest command should overwrite stale pending commands")

    print("backend verification passed")


if __name__ == "__main__":
    main()
