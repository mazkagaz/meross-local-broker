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
    assert config["options"]["mqtt_integrity_enforce"] is True
    assert config["options"]["restrict_agent_writes"] is True
    assert config["options"]["mqtt_auth_rate_limit"] is True
    assert config["schema"]["mqtt_integrity_enforce"] == "bool"
    assert config["schema"]["restrict_agent_writes"] == "bool"


def test_translations_warn_about_experimental_options():
    for language in ("en.yaml", "fr.yaml"):
        configuration = load_yaml(TRANSLATIONS / language)["configuration"]
        for key in ("mqtt_integrity_enforce", "restrict_agent_writes"):
            entry = configuration[key]
            text = f"{entry['name']} {entry['description']}".lower()
            assert "maintainer" in text
            assert "default" in text or "défaut" in text
            assert "appareil" in text or "device" in text


def test_backups_exclude_secret_material():
    config = load_yaml(CONFIG)
    excluded = set(config["backup_exclude"])
    for path in ("agent.secret", "admin.secret", "database.db", "mqtt",
                 "profile_signing.key", "log_redaction.key"):
        assert path in excluded


def test_admin_and_service_hardening_files():
    nginx = (ROOT / "rootfs/etc/nginx/ingress.conf").read_text(encoding="utf-8")
    assert "user www-data;" not in nginx
    assert "pid /var/lib/nginx/nginx.pid;" in nginx
    assert "proxy_set_header X-Admin-Auth %%admin_secret%%;" in nginx
    for service in ROOT.glob("rootfs/etc/services.d/*/down-signal"):
        assert service.read_text(encoding="utf-8").strip() == "TERM"


def test_nginx_worker_temp_paths_are_prepared():
    init = (ROOT / "rootfs/etc/cont-init.d/60-nginx.sh").read_text(
        encoding="utf-8")
    assert "/var/lib/nginx/proxy" in init
    assert "chown -R www-data:www-data /var/lib/nginx" in init
    assert "/data/admin.secret" in init
    assert "%%admin_secret%%" in init


def test_mosquitto_plugins_use_the_current_option_syntax():
    conf = (ROOT / "rootfs/etc/mosquitto/mosquitto.conf").read_text(
        encoding="utf-8")
    assert "plugin /etc/mosquitto/go-auth.so" in conf
    assert "auth_plugin " not in conf
    assert "auth_opt_" not in conf
    assert "plugin_opt_backends http,files" in conf
    assert "plugin_opt_files_password_path /data/auth/auth.pw" in conf
    assert "plugin_opt_files_acl_path /data/auth/auth.acl" in conf
    assert "plugin /etc/mosquitto/mosquitto_disconnections.so" in conf
    assert "plugin_opt_target_topic $SYS/client-disconnections" in conf


def test_agent_auth_files_are_provisioned_before_mosquitto():
    init = (ROOT / "rootfs/etc/cont-init.d/41-broker.sh").read_text(
        encoding="utf-8")
    assert "/data/agent.secret" in init
    assert "/data/auth/auth.pw" in init
    assert "/data/auth/auth.acl" in init
    assert "ensure_auth" in init
    assert "find /data/capture -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +" in init

    script = (ROOT / "rootfs/usr/local/bin/broker.sh").read_text(
        encoding="utf-8")
    assert "--password-file" in script
    assert "AGENT_SECRET_FILE=/data/agent.secret" in script
    assert "AGENT_PASSWORD" not in script
    assert "AUTH_PW_TMP" not in script


def test_mosquitto_build_uses_the_new_dependency_stack():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "ARG MOSQUITTO_COMMIT=99fa50f30e325609394c324c8ff71cfbbe95d8ab" in dockerfile
    assert "ARG GO_PLUGIN_COMMIT=2d2480add26eb4f1e7923a169e813228eb5c87eb" in dockerfile
    assert "ARG DISCONNECTIONS_COMMIT=1bc6c80cc5d58faf35e6168c9667d7e7cd8cbc6c" in dockerfile
    assert "golang-go" in dockerfile
    assert "GOVERSION" not in dockerfile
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
    assert "log_timestamp false" not in dockerfile


def test_mosquitto_uses_native_timestamped_logs():
    conf = (ROOT / "rootfs/etc/mosquitto/mosquitto.conf").read_text(
        encoding="utf-8")
    assert "log_timestamp true" in conf
    assert "log_timestamp false" not in conf
    assert "#log_timestamp_format" in conf


def test_runtime_services_run_as_non_root_users():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "adduser --system --no-create-home --disabled-login --ingroup meross meross" in dockerfile
    assert "adduser meross mosquitto" in dockerfile
    assert "adduser www-data mosquitto" in dockerfile
    assert "chmod o+x /usr /usr/local /usr/local/bin /opt" in dockerfile
    assert "chmod -R a+rX /opt/custom_broker /opt/utils /etc/nginx" in dockerfile

    api = (ROOT / "rootfs/etc/services.d/api/run").read_text(encoding="utf-8")
    agent = (ROOT / "rootfs/usr/local/bin/broker.sh").read_text(encoding="utf-8")
    nginx = (ROOT / "rootfs/etc/services.d/nginx/run").read_text(encoding="utf-8")
    assert "s6-allow-meross.sh" in api
    assert "s6-setuidgid meross /usr/local/bin/api.sh" in api
    assert "s6-setuidgid meross python3 broker_agent.py" in agent
    assert "s6-setuidgid www-data nginx" in nginx


def test_container_uses_trixie_python_313_and_multi_stage_runtime():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM ${BUILD_FROM} AS builder" in dockerfile
    assert "FROM ${BUILD_FROM} AS runtime" in dockerfile
    assert "COPY --from=builder /out/ /" in dockerfile
    assert "COPY --from=builder /wheels /wheels" in dockerfile
    assert "--no-index --find-links /wheels" in dockerfile
    assert "python3-dbus" in dockerfile
    assert "dbus-python" not in dockerfile
    assert "libglib2.0-0t64" in dockerfile
    assert "libssl3t64" in dockerfile


def test_runtime_requirements_drop_unused_and_python313_incompatible_packages():
    requirements = (
        ROOT / "rootfs/opt/custom_broker/requirements.txt"
    ).read_text(encoding="utf-8")
    assert "dbus-python==" not in requirements
    assert "asyncio-mqtt==" not in requirements
