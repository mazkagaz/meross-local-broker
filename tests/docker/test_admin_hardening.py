"""Deployment contract for the admin ingress hardening."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NGINX = ROOT / "meross_local_broker/rootfs/etc/nginx/ingress.conf"
INIT = ROOT / "meross_local_broker/rootfs/etc/cont-init.d/60-nginx.sh"


def test_nginx_injects_the_per_install_secret():
    text = NGINX.read_text(encoding="utf-8")
    assert "X-Admin-Auth %%admin_secret%%" in text
    assert "X-Admin-Auth local-ingress" not in text


def test_init_generates_and_injects_the_admin_secret():
    text = INIT.read_text(encoding="utf-8")
    assert "/data/admin.secret" in text
    assert "%%admin_secret%%" in text
    assert "chmod 640" in text
