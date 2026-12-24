import json

import pytest

from shop.common import store, switches
from shop.common.release import go_back, release


@pytest.fixture(autouse=True)
def files(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEMETRY_DB_PATH", str(tmp_path / "telemetry.db"))
    monkeypatch.setenv("SWITCHES_PATH", str(tmp_path / "switches.json"))
    store.create_tables()
    store.add_release("orders", "v1", "build-1", {"URL": "good", "WAIT": 2}, "First")
    return tmp_path


def test_switch_without_settings_is_on(files):
    assert not switches.get("orders", "broken")
    (files / "switches.json").write_text(json.dumps({"orders": {"broken": {}}}))
    assert switches.get("orders", "broken")
    assert not switches.get("payments", "broken")


def test_rolling_back_the_build_turns_its_switch_off(files):
    new = release("orders", "New build", {}, new_build=True)
    switch = {"orders": {"new_code": {"build": new["code"]}}}
    (files / "switches.json").write_text(json.dumps(switch))
    assert switches.get("orders", "new_code")
    go_back("orders")
    assert not switches.get("orders", "new_code")


def test_release_keeps_other_settings_and_roll_back_restores_them():
    new = release("orders", "Change URL", {"URL": "bad"}, new_build=False)
    assert (new["version"], new["code"]) == ("v2", "build-1")
    assert new["config"] == {"URL": "bad", "WAIT": 2}
    old = go_back("orders")
    assert (old["version"], old["config"]["URL"]) == ("v1", "good")
    assert release("orders", "Next", {}, new_build=True)["version"] == "v3"
