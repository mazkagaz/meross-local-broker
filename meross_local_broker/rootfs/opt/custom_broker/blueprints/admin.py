# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
"""Admin API.

nginx exposes this blueprint only to the Home Assistant Supervisor; public
access is limited to explicit local debugging. Keep the network restriction in
nginx rather than depending on request headers.
"""
from logger import get_logger
import admin_secret
from typing import Dict, List

from flask import jsonify, request
from flask import Blueprint
from db_helper import dbhelper
from model.enums import EventType
from model.db_models import Device
from model.exception import BadRequestError
from constants import DEFAULT_USER_ID
from agent_secret import rotate_auth
from s6 import service_manager
from setup import setup_account
from profiles import get_catalog, reload_catalog
import profile_match
from capture import DEFAULT_DURATION_S, DEFAULT_MAX_BYTES, get_capture_manager
from log_redaction import redact_text
from datetime import datetime, timezone


admin_blueprint = Blueprint('admin', __name__)
_LOGGER = get_logger(__name__)
_ADMIN_AUTH_HEADER = "X-Admin-Auth"

def _require_admin_auth():
    expected = admin_secret.current()
    if not expected or request.headers.get(_ADMIN_AUTH_HEADER) != expected:
        return jsonify({"error": "admin authentication required"}), 403
    if (request.method in ("POST", "PUT", "PATCH", "DELETE")
            and request.headers.get("X-Requested-With") != "XMLHttpRequest"):
        return jsonify({"error": "missing request marker"}), 403
    return None


@admin_blueprint.before_request
def _check_admin_auth():
    return _require_admin_auth()


def _serialized_devices(devices) -> List[Dict]:
    """Serialize devices and attach their matched profile, when available."""
    serialized = Device.serialize_list(devices)
    try:
        matches = profile_match.match_devices(
            get_catalog(), devices, dbhelper.get_device_ability)
    except Exception as ex:  # noqa: BLE001 - the list must not fail on profiles
        _LOGGER.warning("Device profile matching failed: %s", ex)
        matches = {}
    for item in serialized:
        info = matches.get(item.get("uuid"))
        item["profile"] = ({
            "id": info["id"],
            "version": info["version"],
            "source": info["source"],
            "hash": info["hash"],
            "requiresEngine": info["requires_engine"],
        } if info else None)
    return serialized


@admin_blueprint.route('/profiles/reload', methods=['POST'])
def reload_profiles():
    """Reload bundled profiles and the /data overrides."""
    result = reload_catalog()
    _LOGGER.info("Device profiles reloaded: %s profile(s), diff %s",
                 result["count"], result["diff"])
    return jsonify(result)


@admin_blueprint.route('/auth/revokeAll', methods=['POST'])
def revoke_all_sessions():
    """Revoke all HTTP session tokens of the local account.

    HTTP scope only: the MQTT key, paired devices and the admin ingress are
    left untouched. Every HTTP client (integration, Web UI, pairer) must log
    in again.
    """
    n = dbhelper.delete_all_user_tokens(DEFAULT_USER_ID)
    dbhelper.store_event(EventType.USER_TOKENS_REVOKED,
                         user_id=str(DEFAULT_USER_ID),
                         details=f"All HTTP session tokens revoked ({n}).")
    _LOGGER.warning("All HTTP session tokens revoked for user %s (%d).",
                    DEFAULT_USER_ID, n)
    return jsonify({"revoked": n})


@admin_blueprint.route('/capture/status', methods=['GET'])
def capture_status():
    return jsonify(get_capture_manager().status() or {})


@admin_blueprint.route('/capture/start', methods=['POST'])
def capture_start():
    body = request.get_json(force=True, silent=True) or {}
    uuid = body.get("uuid")
    if not uuid and body.get("scope", "device") not in ("all", "wildcard"):
        raise BadRequestError("Missing device uuid")
    try:
        status = get_capture_manager().start(
            {
                "uuid": uuid,
                "type": body.get("type"),
                "firmware": body.get("firmware"),
                "abilities": body.get("abilities") or [],
            },
            duration_s=body.get("duration_s", DEFAULT_DURATION_S),
            max_bytes=body.get("max_bytes", DEFAULT_MAX_BYTES),
            scope=body.get("scope", "device"))
    except (TypeError, ValueError) as ex:
        raise BadRequestError(str(ex))
    return jsonify(status)


@admin_blueprint.route('/capture/stop', methods=['POST'])
def capture_stop():
    return jsonify(get_capture_manager().stop() or {})


@admin_blueprint.route('/capture/draft', methods=['POST'])
def capture_draft():
    body = request.get_json(force=True, silent=True) or {}
    device_type = body.get("type")
    if not device_type:
        raise BadRequestError("Missing device type")
    try:
        result = get_capture_manager().build_draft(str(device_type))
    except ValueError as ex:
        raise BadRequestError(str(ex))
    return jsonify(result)


@admin_blueprint.route('/users/<int:user_id>/rotate-mqtt-key', methods=['POST'])
def rotate_user_mqtt_key(user_id):
    """Rotate a user MQTT key; existing devices must be paired again."""
    if request.get_json(silent=True) != {"confirm": "ROTATE"}:
        return jsonify({"error": "confirmation required"}), 400
    user = dbhelper.get_user_by_id(user_id)
    if user is None:
        return jsonify({"error": "user not found"}), 404
    key = dbhelper.rotate_mqtt_key(user)
    _LOGGER.warning("MQTT key rotated for user %s; re-pair devices", user_id)
    return jsonify({
        "user_id": user_id,
        "mqtt_key": key,
        "warning": "Existing devices must be paired again.",
    })


@admin_blueprint.route('/devices', methods=['GET'])
def list_devices() -> List[Dict]:
    """ List all devices """
    devices = dbhelper.get_all_devices()
    return jsonify(_serialized_devices(devices))


@admin_blueprint.route('/devices/<uuid>', methods=['PUT'])
def update_device(uuid: str) -> Dict:
    """ Update the given device """
    device_patch = request.get_json(force=True)

    # Check if the given device exists
    device = dbhelper.get_device_by_uuid(device_uuid=uuid)
    if device is None:
        _LOGGER.warning("Device with UUID %s does not exist", uuid)
        raise BadRequestError(msg=f"Device with UUID {uuid} does not exist")

    # Path supported methods: device name
    name = device_patch.get("dev_name")
    if name is not None:
        name = str(name).strip()
        if not name:
            raise BadRequestError("Device name cannot be empty")
        if len(name) > 128:
            raise BadRequestError("Device name must be at most 128 characters")
        if dbhelper.is_device_name_used(name, exclude_uuid=uuid):
            raise BadRequestError("Device name is already used")
        device.dev_name = name
        del device_patch["dev_name"]

    # Raise an error if the user has tried to update any other attribute
    if len(device_patch.keys()) > 0:
        _LOGGER.warning("Unsupported patch arguments: %s", ",".join(device_patch.keys()))
        raise BadRequestError("Unsupported patch arguments: %s" % ",".join(device_patch.keys()))

    dbhelper.update_device(device)

    return jsonify(_serialized_devices([device])[0])


@admin_blueprint.route('/devices/<uuid>', methods=['DELETE'])
def forget_device(uuid: str):
    """Remove a paired device and revoke its broker credentials.

    Revoking the MAC keeps the device from reconnecting with the credentials it
    already holds; it stays refused until a new pairing calls /v1/Device/claim.
    """
    device = dbhelper.get_device_by_uuid(device_uuid=uuid)
    if device is None:
        raise BadRequestError(msg=f"Device with UUID {uuid} does not exist")
    dbhelper.revoke_device(device.mac)
    user_id = device.user_id
    if not dbhelper.delete_device(uuid):
        raise BadRequestError(msg=f"Device with UUID {uuid} does not exist")
    if user_id is not None:
        dbhelper.add_pending_unbind(device_uuid=uuid, user_id=user_id)
    _LOGGER.warning("Device %s (%s) has been forgotten and revoked", uuid, device.mac)
    return '', 204


@admin_blueprint.route('/subdevices', methods=['GET'])
def list_subdevices() -> List[Dict]:
    """ List all subdevices """
    subdevices = dbhelper.get_all_subdevices()
    return jsonify(Device.serialize_list(subdevices))


@admin_blueprint.route('/services', methods=['GET'])
def list_services() -> List[Dict]:
    """ List services """
    services = service_manager.get_services_info()
    return jsonify([s.serialize() for s in services])


@admin_blueprint.route('/services/<service_name>/execute/<command>', methods=['POST'])
def execute_service_command(service_name: str, command: str):
    """ Executes a command on a service """
    cmd = command.lower()
    if cmd == "start": 
        return_code, stdout = service_manager.start_service(service_name)
    elif cmd == "stop":
        return_code, stdout = service_manager.stop_service(service_name)
    elif cmd == "restart":
        return_code, stdout = service_manager.restart_service(service_name)
    else:
        raise BadRequestError(msg="Invalid command specified.")
    return jsonify({
        "return_code": return_code,
        "output": stdout
    })


@admin_blueprint.route('/agent/rotate-secret', methods=['POST'])
def rotate_agent_secret():
    """Rotate the Local Agent secret and realign Mosquitto/go-auth.

    The operation intentionally stops the agent, writes the new secret and
    auth files, restarts MQTT Service and starts the agent again. The secret
    is never returned by the API.
    """
    steps = []
    return_code, output = service_manager.stop_service("Local Agent")
    steps.append({"step": "stop-agent", "return_code": return_code,
                  "output": output})
    if return_code != 0:
        return jsonify({"ok": False, "steps": steps}), 502

    try:
        rotate_auth(
            "/data/agent.secret",
            "/data/auth/auth.pw",
            "/data/auth/auth.acl",
        )
        steps.append({"step": "write-secret", "ok": True})
    except Exception as err:  # noqa: BLE001 - report the failed step
        _LOGGER.exception("Unable to rotate the Local Agent secret")
        steps.append({"step": "write-secret", "ok": False,
                      "error": str(err)})
        service_manager.start_service("Local Agent")
        return jsonify({"ok": False, "steps": steps}), 500

    return_code, output = service_manager.restart_service("MQTT Service")
    steps.append({"step": "restart-mqtt", "return_code": return_code,
                  "output": output})
    if return_code != 0:
        return jsonify({"ok": False, "steps": steps}), 502

    return_code, output = service_manager.start_service("Local Agent")
    steps.append({"step": "start-agent", "return_code": return_code,
                  "output": output})
    if return_code != 0:
        return jsonify({"ok": False, "steps": steps}), 502

    return jsonify({"ok": True, "steps": steps})


@admin_blueprint.route('/services/<service_name>/log', methods=['GET'])
def get_service_log(service_name: str):
    """ Returns the log of the given service.

    Logs are pseudonymized by default. ``?redacted=0`` requests raw lines.
    """
    full = request.args.get('full', '').lower() in ('1', 'true', 'yes')
    lines = service_manager.get_log(
        service_name, tail=None if full else 100)
    if request.args.get('redacted', '').lower() not in ('0', 'false', 'no'):
        lines = [redact_text(line) for line in lines]
    return jsonify(lines)


@admin_blueprint.route('/configuration', methods=['GET'])
def get_account():
    """ Returns the configured account """
    # Get the configured account
    configuration = dbhelper.get_configuration()
    if configuration is None:
        _LOGGER.warning("Invalid/Missing userid %s in the DB. Please set it again.", DEFAULT_USER_ID)
        return jsonify(None)
    return jsonify(configuration.serialize())


@admin_blueprint.route('/configuration', methods=['PUT'])
def set_account():
    """ Configures the Meross Account to be use as authentication method """
    # Arg checks
    payload = request.get_json(force=True)
    if payload is None:
        raise BadRequestError(msg=f"Missing json payload.")
    login: str = (payload.get('email') or '').strip()
    password: str = payload.get('password')
    if not login:
        raise BadRequestError(msg=f"Missing or invalid local login.")
    if password is None or password == '':
        raise BadRequestError(msg=f"Missing or invalid password.")

    # Local-only account: never contact or store Meross cloud credentials.
    user = setup_account(email=login, password=password)

    # As soon as the Account is set, we need to restart the mosquitto and the broker services
    _LOGGER.warning("Restarting broker & MQTT services (due to account configuration changes)")
    service_manager.restart_service("Local Agent")
    service_manager.restart_service("MQTT Service")

    # TODO: Restart/Reload broker?
    return jsonify(user.serialize())


@admin_blueprint.route('/events', methods=['GET'])
def get_events():
    """ Returns the latest events """
    # Arg checks
    
    args = request.args
    limit = args.get('limit')
    if limit is not None:
        try:
            limit = int(limit)
            if limit <= 0:
                raise ValueError()
        except ValueError as e:
            raise BadRequestError(msg="Invalid limit parameter specified. Limit must be a positive integer or null.")

    event_type = args.get('eventType')
    if event_type is not None:
        try:
            event_type = EventType(event_type)
        except ValueError as e:
            raise BadRequestError(msg=f"Invalid eventType parameter specified: {event_type}.")

    from_timestamp = args.get('fromTimestamp')
    if from_timestamp is not None:
        try:
            from_timestamp = datetime.fromtimestamp(float(from_timestamp), timezone.utc)
        except (ValueError,TypeError) as e:
            raise BadRequestError(msg=f"Invalid fromTimestamp parameter specified: {from_timestamp}.")

    to_timestamp = args.get('toTimestamp')
    if to_timestamp is not None:
        try:
            to_timestamp = datetime.fromtimestamp(float(to_timestamp), timezone.utc)
        except (ValueError,TypeError) as e:
            raise BadRequestError(msg=f"Invalid toTimestamp parameter specified: {to_timestamp}.")

    device_uuid = args.get('deviceUuid')
    sub_device_id = args.get('subDeviceId')
    user_id = args.get('userId')

    events = dbhelper.get_events(limit=limit, event_type=event_type, device_uuid=device_uuid, sub_device_id=sub_device_id, user_id=user_id, from_timestamp=from_timestamp, to_timestamp=to_timestamp)
    
    # TODO: Restart/Reload broker?
    return jsonify([e.serialize() for e in events])