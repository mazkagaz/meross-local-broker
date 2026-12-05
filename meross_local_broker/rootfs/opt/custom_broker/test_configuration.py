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


def test_addon_declares_documentation_url():
    config = load_yaml(CONFIG)
    assert config["url"] == "https://github.com/mazkagaz/meross-local-broker"


def test_agent_secret_is_excluded_from_addon_backups():
    config = load_yaml(CONFIG)
    assert "agent.secret" in config["backup_exclude"]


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


def test_mosquitto_plugins_use_the_current_option_syntax():
    conf = (ROOT / "rootfs/etc/mosquitto/mosquitto.conf").read_text(
        encoding="utf-8")
    assert "plugin /etc/mosquitto/go-auth.so" in conf
    assert "auth_plugin " not in conf
    assert "auth_opt_" not in conf
    assert "plugin_opt_backends http,files" in conf
    assert "plugin_opt_files_password_path /etc/mosquitto/auth.pw" in conf
    assert "plugin_opt_files_acl_path /etc/mosquitto/auth.acl" in conf
    assert "plugin /etc/mosquitto/mosquitto_disconnections.so" in conf
    assert "plugin_opt_target_topic $SYS/client-disconnections" in conf


def test_agent_auth_files_are_provisioned_before_mosquitto():
    init = (ROOT / "rootfs/etc/cont-init.d/41-broker.sh").read_text(
        encoding="utf-8")
    assert "/data/agent.secret" in init
    assert "/etc/mosquitto/auth.pw" in init
    assert "/etc/mosquitto/auth.acl" in init
    assert "ensure_auth" in init

    script = (ROOT / "rootfs/usr/local/bin/broker.sh").read_text(
        encoding="utf-8")
    assert "--password-file" in script
    assert "AGENT_SECRET_FILE=/data/agent.secret" in script
    assert "AGENT_PASSWORD" not in script
    assert "AUTH_PW_TMP" not in script


def test_mosquitto_build_uses_the_new_dependency_stack():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "MOSQUITTO='2.1.2'" in dockerfile
    assert "MOSQUITTO_GO_COMMIT='3.0.0'" in dockerfile
    assert "GOVERSION=1.24.3" in dockerfile
    assert "libcjson-dev" in dockerfile
    assert "libsqlite3-dev" in dockerfile
    assert "WITH_CJSON=OFF" not in dockerfile
    assert "WITH_WEBSOCKETS_BUILTIN=ON" in dockerfile
    assert "WITH_TESTS=OFF" in dockerfile
    assert "warmcat/libwebsockets" not in dockerfile
    assert "sed -i '/#include <mosquitto_broker.h>/d" in dockerfile
    assert 'sed -i \'/#include "mosquitto_broker.h"/d' in dockerfile
    assert "chmod o+x /etc /etc/mosquitto" in dockerfile
    assert "chmod o+x /var && chmod -R a+rX /var/www" in dockerfile
