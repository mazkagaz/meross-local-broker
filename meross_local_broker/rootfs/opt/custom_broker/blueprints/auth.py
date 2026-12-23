# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
import re
from enum import Enum
from compat import HttpApiError

from logger import get_logger
from typing import Dict, Optional, Tuple

from flask import Blueprint, g, request

from authentication import _user_login
from constants import TOKEN_IDLE_TTL
from db_helper import dbhelper
from decorator import meross_http_api
from messaging import make_api_response
from model.exception import TokenError
from packaging.version import Version, parse as parse_version, InvalidVersion
from time_utils import as_utc


auth_blueprint = Blueprint('auth', __name__)
_LOGGER = get_logger(__name__)


@auth_blueprint.route('/signIn', methods=['POST'])
@meross_http_api(login_required=False)
def sign_in(api_payload: Dict, *args, **kwargs):
    email = api_payload.get("email")
    password = api_payload.get("password")
    encryption = api_payload.get("encryption", 0)

    if encryption == 1:
        providing_pre_hashed_password = True
    elif encryption == 0:
        providing_pre_hashed_password = False
    else:
        raise HttpApiError("Invalid or unsupported encryption flag. Only accepted value is 1.")
    
    if email is None:
        raise HttpApiError("Missing email parameter")
    if password is None:
        raise HttpApiError("Missing password parameter")

    user, token = _user_login(email, password, providing_pre_hashed_password)
    _LOGGER.info("User: %s successfully logged in" % email)
    data = {
        "token": token,
        "key": str(user.mqtt_key),
        "userid": str(user.user_id),
        "email": str(user.email),
        "domain": str(request.scheme + "://" + request.host),
        "mqttDomain": "",
        "mfaLockExpire": 0
    }
    return make_api_response(data=data)


@auth_blueprint.route('/Login', methods=['POST'])
@meross_http_api(login_required=False)
def login(api_payload: Dict, *args, **kwargs):
    """DEPRECATED METHOD. Left for backward compatibility"""
    email = api_payload.get("email")
    password = api_payload.get("password")
    
    if email is None:
        raise HttpApiError("Missing email parameter")
    if password is None:
        raise HttpApiError("Missing password parameter")

    # _user_login computes the effective MD5 secret and upgrades a legacy
    # hash with that same secret. Upgrading here with the raw password would
    # make the subsequent MD5 verification fail.
    user, token = _user_login(email, password, False)
    _LOGGER.info("User: %s successfully logged in" % email)
    data = {
        "token": token,
        "key": str(user.mqtt_key),
        "userid": str(user.user_id),
        "email": str(user.email)
    }
    return make_api_response(data=data)


@auth_blueprint.route('/session', methods=['POST'])
@meross_http_api(login_required=True)
def session_info(api_payload: Dict, *args, **kwargs):
    """Return the expiry dates of the current session token.

    The decorator has already validated the token: an expired or invalid
    token is refused (1022) before reaching this handler, so this endpoint
    never returns a past date. Dates are serialized as ISO 8601 UTC with the
    +00:00 offset. `session_idle_expires_at` is purely informational.
    """
    ut = dbhelper.get_user_token(g.user_token)
    if ut is None:
        raise TokenError("token_invalid")
    return make_api_response(data={
        "session_expires_at": as_utc(ut.absolute_expires_at).isoformat(),
        "session_idle_expires_at": as_utc(ut.last_used_at + TOKEN_IDLE_TTL).isoformat(),
    })


def _parse_client_version(user_agent: str) -> Tuple[str, Optional[str]]:
    """Returns the client type and its version, if available"""
    if user_agent is None:
        return ClientType.UNKNOWN, None
    version = re.fullmatch(r"MerossIOT\/(.*)", user_agent)
    if version is not None:
        return ClientType.HA_LIBRARY, version.group(1)
    return ClientType.UNKNOWN, None


class ClientType(Enum):
    HA_LIBRARY="MerossIOT",
    UNKNOWN=""
