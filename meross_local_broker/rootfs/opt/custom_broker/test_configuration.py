# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
"""Tests for the experimental broker options and their UI warnings."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config.yaml"
TRANSLATIONS = ROOT / "translations"


def load_yaml(path):
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def test_experimental_options_are_disabled_by_default():
    config = load_yaml(CONFIG)
    assert config["options"]["mqtt_integrity_enforce"] is False
    assert config["options"]["restrict_agent_writes"] is False
    assert config["schema"]["mqtt_integrity_enforce"] == "bool"
    assert config["schema"]["restrict_agent_writes"] == "bool"


def test_translations_warn_about_experimental_options():
    for language in ("en.yaml", "fr.yaml"):
        configuration = load_yaml(TRANSLATIONS / language)["configuration"]
        for key in ("mqtt_integrity_enforce", "restrict_agent_writes"):
            entry = configuration[key]
            text = f"{entry['name']} {entry['description']}".lower()
            assert "test" in text
            assert "maintainer" in text
            assert "appareil" in text or "device" in text


def test_admin_and_service_hardening_files():
    nginx = (ROOT / "rootfs/etc/nginx/ingress.conf").read_text(encoding="utf-8")
    assert "user www-data;" in nginx
    assert "proxy_set_header X-Admin-Auth local-ingress;" in nginx
    for service in ROOT.glob("rootfs/etc/services.d/*/down-signal"):
        assert service.read_text(encoding="utf-8").strip() == "TERM"


def test_nginx_worker_temp_paths_are_prepared():
    init = (ROOT / "rootfs/etc/cont-init.d/60-nginx.sh").read_text(
        encoding="utf-8")
    assert "/var/lib/nginx/proxy" in init
    assert "chown -R www-data:www-data /var/lib/nginx" in init


def test_mosquitto_auth_plugin_is_reachable_after_privilege_drop():
    conf = (ROOT / "rootfs/etc/mosquitto/mosquitto.conf").read_text(
        encoding="utf-8")
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "auth_plugin /etc/mosquitto/go-auth.so" in conf
    assert "chmod o+x /etc /etc/mosquitto" in dockerfile
