"""Defines protocol utilities and model"""
import json
import random
import string
import time
from hashlib import md5


def _build_mqtt_message(method: str, namespace: str, payload: dict, dev_key: str,
                        header_from: str = '/_agent',
                        extra_header: dict | None = None,
                        message_id: str | None = None,
                        trigger_src: str = 'Agent'):
    # Generate a random 16 byte string when no incoming messageId is reused.
    if message_id is None:
        randomstring = ''.join(random.SystemRandom().choice(
            string.ascii_uppercase + string.digits) for _ in range(16))
        md5_hash = md5()
        md5_hash.update(randomstring.encode('utf8'))
        message_id = md5_hash.hexdigest().lower()
    timestamp = int(round(time.time()))

    # Hash the messageId, the key and the timestamp
    md5_hash = md5()
    strtohash = f"{message_id}{dev_key}{timestamp}"
    md5_hash.update(strtohash.encode("utf8"))
    signature = md5_hash.hexdigest().lower()

    data = {
        "header":
            {
                "from": header_from,
                "messageId": message_id,  # Example: "122e3e47835fefcd8aaf22d13ce21859"
                "method": method,  # Example: "GET",
                "namespace": namespace,  # Example: "Appliance.System.All",
                "payloadVersion": 1,
                "sign": signature,  # Example: "b4236ac6fb399e70c3d61e98fcb68b74",
                "timestamp": timestamp,
                'triggerSrc': trigger_src
            },
        "payload": payload
    }
    if extra_header:
        data["header"].update(extra_header)
    strdata = json.dumps(data)
    return strdata.encode("utf-8"), message_id
