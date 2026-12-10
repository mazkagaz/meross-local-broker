"""Contract checks for the cover module."""
import yaml
from pathlib import Path
from profile_engine import ProfileMeta, compile_profile

STATE = "Appliance.RollerShutter.State"


def test_cover_module_adds_auto_adjust():
    data = yaml.safe_load((
        Path(__file__).with_name("device_profiles") / "mrs100.yaml").read_text())
    data["behavior"] = [{
        "name": "meross.cover", "version": "1",
        "options": {"configuration": True},
    }]
    compiled = compile_profile(
        ProfileMeta("meross.mrs100", data["profile"]["version"],
                    "test", None, None, data), abilities=[STATE])
    assert compiled.errors == []
    assert "auto_adjust" in compiled.entities


def test_cover_module_adds_signal_durations():
    data = yaml.safe_load((
        Path(__file__).with_name("device_profiles") / "mrs.yaml").read_text())
    data["behavior"] = [{
        "name": "meross.cover", "version": "1",
        "options": {"configuration": True, "signal_durations": True},
    }]
    compiled = compile_profile(
        ProfileMeta("meross.mrs", data["profile"]["version"],
                    "test", None, None, data), abilities=[STATE])
    assert compiled.errors == []
    assert "signal_open" in compiled.entities
    assert "signal_close" in compiled.entities
