"""Deployment contracts for the broker P2 hardening."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BROKER = ROOT / "meross_local_broker/rootfs/opt/custom_broker"
sys.path.insert(0, str(BROKER))

import mqtt_tls  # noqa: E402


def test_auxiliary_mqtt_tls_verifies_hostnames():
    context = mqtt_tls.build_context()
    assert context.check_hostname is True


def test_signature_freshness_is_bounded():
    from decorator import MAX_SIGNATURE_AGE_MS
    assert MAX_SIGNATURE_AGE_MS <= 15 * 60 * 1000


def test_service_logs_are_redacted_unless_explicitly_raw():
    source = (BROKER / "blueprints/admin.py").read_text(encoding="utf-8")
    assert "?redacted=0" in source
    assert "redact_text(line)" in source


def test_python_dependencies_are_hash_locked():
    runtime = (BROKER / "requirements.lock").read_text(encoding="utf-8")
    tests_lock = (BROKER / "requirements_ci.lock").read_text(encoding="utf-8")
    assert "--hash=sha256:" in runtime
    assert "--hash=sha256:" in tests_lock


def test_container_builds_and_uses_a_hash_locked_wheelhouse():
    dockerfile = (ROOT / "meross_local_broker/Dockerfile").read_text(encoding="utf-8")
    assert "pip download --dest /wheels --require-hashes" in dockerfile
    assert "COPY --from=builder /wheels /wheels" in dockerfile
    assert "--no-index --find-links /wheels" in dockerfile


def test_published_images_require_a_signature_check():
    builder = (ROOT / ".github/workflows/builder.yaml").read_text(encoding="utf-8")
    assert "cosign verify" in builder
    assert "Verify the image signature" in builder


def test_builder_has_controlled_proof_mode():
    builder = (ROOT / ".github/workflows/builder.yaml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in builder
    assert "proof_tag:" in builder
    assert 'test "${#PROOF_TAG}" -le 128' in builder
    assert '[[ "${PROOF_TAG}" =~ ^cosign-proof-[0-9]{8}-[0-9]+$ ]]' in builder
    assert "grep -Eq" not in builder

    proof = builder.split(
        "Build ${{ matrix.arch }} proof image", 1)[1].split(
        "Verify the image signature", 1)[0]
    assert "github.event_name == 'workflow_dispatch'" in proof
    proof_tags = proof.split("image-tags: |", 1)[1].split("version:", 1)[0]
    assert "needs.prepare.outputs.proof_tag" in proof_tags
    assert "latest" not in proof_tags
    assert "needs.prepare.outputs.version" not in proof_tags

    normal = builder.split(
        "Build ${{ matrix.arch }} image", 1)[1].split(
        "Build ${{ matrix.arch }} proof image", 1)[0]
    assert "github.event_name != 'workflow_dispatch'" in normal
    normal_tags = normal.split("image-tags: |", 1)[1].split("version:", 1)[0]
    assert "needs.prepare.outputs.version" in normal_tags
    assert "latest" in normal_tags
    assert 'image="ghcr.io/${{ github.repository_owner }}/${{ matrix.image }}:${tag}"' not in builder
    assert 'image="${{ matrix.image }}:${tag}"' in builder

