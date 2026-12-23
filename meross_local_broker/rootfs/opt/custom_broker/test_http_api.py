# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
"""API compatibility checks. Run with: python3 -m unittest test_http_api."""
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

CONTRACTS = Path(__file__).parent / "contracts"


def assert_contract(name, data):
    import jsonschema
    schema = json.loads((CONTRACTS / name).read_text(encoding="utf-8"))
    jsonschema.validate(data, schema)


class HttpApiCompatibilityTest(unittest.TestCase):
    INGRESS = {'X-Ingress-Path': '/api/hassio_ingress/test',
               'X-Admin-Auth': 'local-ingress',
               'X-Requested-With': 'XMLHttpRequest'}

    @classmethod
    def setUpClass(cls):
        # Rebind before importing the API, whose import initializes the database.
        os.environ['ADMIN_AUTH_SECRET'] = 'local-ingress'
        # Never open or modify the configured /data database during these tests.
        import database
        from sqlalchemy import create_engine

        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        engine = create_engine(f"sqlite:///{Path(temporary.name) / 'api.db'}")
        cls.addClassCleanup(engine.dispose)
        original_bind = database.db_session.session_factory.kw['bind']
        database.db_session.remove()
        database.db_session.configure(bind=engine)
        cls.addClassCleanup(database.db_session.configure, bind=original_bind)
        cls.addClassCleanup(database.db_session.remove)
        engine_patch = patch.object(database, 'engine', engine)
        engine_patch.start()
        cls.addClassCleanup(engine_patch.stop)

        import http_api
        cls.app = http_api.app
        cls.database = database

    def setUp(self):
        self.database.db_session.remove()
        self.database.Base.metadata.drop_all(bind=self.database.engine)
        self.database.init_db()
        from db_helper import dbhelper
        self.user = dbhelper.add_update_user(
            email='test@example.com', password='test-password',
            user_id=1, user_key='0123456789abcdef0123456789abcdef')
        self.user_id = str(self.user.user_id)
        self.mqtt_key = self.user.mqtt_key
        self.client = self.app.test_client()
        self.client.environ_base['HTTP_X_ADMIN_AUTH'] = 'local-ingress'
        self.client.environ_base['HTTP_X_REQUESTED_WITH'] = 'XMLHttpRequest'
        from rate_limit import login_rate_limiter
        login_rate_limiter.reset()
        from blueprints.devs import mqtt_login_rate_limiter
        mqtt_login_rate_limiter.reset()

    def tearDown(self):
        from rate_limit import login_rate_limiter
        login_rate_limiter.reset()
        from blueprints.devs import mqtt_login_rate_limiter
        mqtt_login_rate_limiter.reset()
        self.database.db_session.remove()

    @staticmethod
    def envelope(payload):
        from constants import _SECRET
        params = base64.b64encode(json.dumps(payload).encode()).decode()
        timestamp = str(int(time.time() * 1000))
        nonce = f"testnonce{time.time_ns()}"
        signature = hashlib.md5(f'{_SECRET}{timestamp}{nonce}{params}'.encode()).hexdigest()
        return dict(params=params, timestamp=timestamp, nonce=nonce, sign=signature)

    def sign_in(self, form=False):
        envelope = self.envelope(dict(email='test@example.com', password='test-password'))
        kwargs = {'data': envelope} if form else {'json': envelope}
        return self.client.post('/v1/Auth/signIn', **kwargs)

    def test_stale_and_replayed_signatures_are_refused(self):
        from constants import _SECRET
        payload = {'email': 'test@example.com', 'password': 'test-password'}
        params = base64.b64encode(json.dumps(payload).encode()).decode()
        old = int(time.time() * 1000) - 10 * 60 * 1000
        nonce = 'staletestnonce'
        stale = hashlib.md5(f'{_SECRET}{old}{nonce}{params}'.encode()).hexdigest()
        response = self.client.post('/v1/Auth/signIn', json={
            'params': params, 'timestamp': old, 'nonce': nonce, 'sign': stale})
        self.assertEqual(response.status_code, 400)

        envelope = self.envelope(payload)
        first = self.client.post('/v1/Auth/signIn', json=envelope)
        self.assertEqual(first.status_code, 200)
        second = self.client.post('/v1/Auth/signIn', json=envelope)
        self.assertEqual(second.status_code, 400)

    def test_signed_json_and_form_login_and_authenticated_request(self):
        for form in (False, True):
            with self.subTest(form=form):
                response = self.sign_in(form)
                self.assertEqual(response.status_code, 200)
                result = response.get_json()
                self.assertEqual(result['apiStatus'], 0)
                self.assertEqual(result['data']['userid'], self.user_id)
                assert_contract('signin.json', result['data'])
                response = self.client.post(
                    '/v1/Device/devList', json=self.envelope({}),
                    headers={'Authorization': f"Basic {result['data']['token']}"})
                self.assertEqual(response.get_json(), {'apiStatus': 0, 'info': None, 'data': []})
                assert_contract('devlist.json', response.get_json()['data'])

    def test_invalid_signature_returns_meross_error(self):
        envelope = self.envelope({})
        envelope['sign'] = 'invalid'
        response = self.client.post('/v1/Auth/signIn', data=envelope)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['info'], 'Key verification failed')

    def test_non_object_json_returns_bad_request(self):
        response = self.client.post('/v1/Auth/signIn', json=[])
        self.assertEqual(response.status_code, 400)

    def test_client_version_parser_handles_meross_iot_user_agent(self):
        from blueprints.auth import ClientType, _parse_client_version
        self.assertEqual(
            _parse_client_version("MerossIOT/1.2.3"),
            (ClientType.HA_LIBRARY, "1.2.3"))
        self.assertEqual(
            _parse_client_version(None),
            (ClientType.UNKNOWN, None))

    def test_legacy_login_upgrades_with_the_effective_md5_secret(self):
        from db_helper import dbhelper
        from utilities import _hash_password
        legacy_hash = _hash_password(
            self.user.salt, hashlib.md5(b'test-password').hexdigest())
        dbhelper.set_user_password_hash(self.user, legacy_hash)
        response = self.client.post(
            '/v1/Auth/Login',
            json=self.envelope({'email': 'test@example.com',
                                'password': 'test-password'}),
            headers={'User-Agent': 'MerossIOT/0.4.5'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['apiStatus'], 0)

    def test_numeric_timestamp_signature_is_accepted(self):
        from constants import _SECRET
        payload = {'email': 'test@example.com', 'password': 'test-password'}
        params = base64.b64encode(json.dumps(payload).encode()).decode()
        timestamp = int(time.time() * 1000)  # JSON number, as sent by the Android pairer.
        nonce = 'testnonce'
        signature = hashlib.md5(
            f'{_SECRET}{timestamp}{nonce}{params}'.encode()).hexdigest()
        response = self.client.post('/v1/Auth/signIn', json={
            'params': params, 'timestamp': timestamp,
            'nonce': nonce, 'sign': signature})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['apiStatus'], 0)

    def test_malformed_params_payload_returns_bad_request(self):
        from constants import _SECRET
        envelope = self.envelope({})
        envelope['params'] = 'not-base64!'
        envelope['sign'] = hashlib.md5(
            f"{_SECRET}{envelope['timestamp']}{envelope['nonce']}{envelope['params']}".encode()
        ).hexdigest()
        response = self.client.post('/v1/Auth/signIn', json=envelope)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['info'], 'Malformed params payload')

    def test_account_password_uses_argon2id(self):
        self.assertTrue(self.user.password.startswith('$argon2id$'))
        self.assertNotIn('test-password', self.user.password)

    def test_legacy_token_table_is_replaced_without_keeping_sessions(self):
        from sqlalchemy import text
        engine = self.database.engine
        with engine.begin() as conn:
            conn.execute(text('DROP TABLE user_tokens'))
            conn.execute(text('CREATE TABLE user_tokens (token VARCHAR(32) PRIMARY KEY, user_id VARCHAR)'))
            conn.execute(text("INSERT INTO user_tokens VALUES ('legacy-token', '1')"))

        self.database.init_db()

        with engine.begin() as conn:
            columns = {row[1] for row in conn.execute(
                text('SELECT * FROM pragma_table_info("user_tokens")'))}
            self.assertIn('token_hash', columns)
            self.assertNotIn('token', columns)
            self.assertEqual(conn.execute(text('SELECT COUNT(*) FROM user_tokens')).scalar(), 0)

    def test_tokens_are_stored_hashed(self):
        from model.db_models import UserToken
        token = self.sign_in().get_json()['data']['token']
        self.database.db_session.remove()
        from db_helper import dbhelper
        stored = dbhelper._s.query(UserToken).first()
        self.assertIsNotNone(stored)
        self.assertNotEqual(stored.token_hash, token)
        self.assertEqual(len(stored.token_hash), 64)

    def test_idle_and_absolute_token_expiry(self):
        token = self.sign_in().get_json()['data']['token']
        headers = {'Authorization': f'Basic {token}'}

        future = datetime.now(timezone.utc) + timedelta(days=8)
        with patch('db_helper._utcnow', return_value=future):
            response = self.client.post('/v1/Device/devList', json=self.envelope({}),
                                        headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['info'], 'token_idle_expired')

        token = self.sign_in().get_json()['data']['token']
        headers = {'Authorization': f'Basic {token}'}
        future = datetime.now(timezone.utc) + timedelta(days=181)
        with patch('db_helper._utcnow', return_value=future):
            response = self.client.post('/v1/Device/devList', json=self.envelope({}),
                                        headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['info'], 'token_expired')

    def test_absolute_ttl_is_180_days(self):
        import constants
        from model.db_models import UserToken
        self.assertEqual(constants.TOKEN_ABSOLUTE_TTL, timedelta(days=180))
        self.sign_in()
        self.database.db_session.remove()
        from db_helper import dbhelper
        stored = dbhelper._s.query(UserToken).first()
        self.assertIsNotNone(stored)
        self.assertEqual(stored.absolute_expires_at - stored.created_at,
                         timedelta(days=180))

    def test_get_user_token_is_read_only(self):
        from model.db_models import UserToken
        token = self.sign_in().get_json()['data']['token']
        self.database.db_session.remove()
        from db_helper import dbhelper
        row = dbhelper.get_user_token(token)
        self.assertIsNotNone(row)
        last_used_at = row.last_used_at
        # Unknown token: None, with no side effect on the stored row.
        self.assertIsNone(dbhelper.get_user_token('unknown-token'))
        self.database.db_session.remove()
        stored = dbhelper._s.query(UserToken).all()
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0].last_used_at, last_used_at)

    def test_session_endpoint_returns_expiry(self):
        from time_utils import as_utc
        from model.db_models import UserToken
        token = self.sign_in().get_json()['data']['token']
        response = self.client.post('/v1/Auth/session', json=self.envelope({}),
                                    headers={'Authorization': f'Basic {token}'})
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result['apiStatus'], 0)
        data = result['data']
        expires = datetime.fromisoformat(data['session_expires_at'])
        self.assertEqual(expires.utcoffset(), timedelta(0))
        idle = datetime.fromisoformat(data['session_idle_expires_at'])
        self.assertEqual(idle.utcoffset(), timedelta(0))
        self.database.db_session.remove()
        from db_helper import dbhelper
        stored = dbhelper._s.query(UserToken).first()
        self.assertEqual(data['session_expires_at'],
                         as_utc(stored.absolute_expires_at).isoformat())

    def test_session_endpoint_never_returns_expired_token(self):
        from compat import ErrorCodes
        from model.db_models import UserToken
        token = self.sign_in().get_json()['data']['token']
        self.database.db_session.remove()
        from db_helper import dbhelper
        stored = dbhelper._s.query(UserToken).first()
        stored.absolute_expires_at = datetime.now(timezone.utc) - timedelta(days=1)
        dbhelper._s.add(stored)
        dbhelper._s.commit()
        response = self.client.post('/v1/Auth/session', json=self.envelope({}),
                                    headers={'Authorization': f'Basic {token}'})
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result['apiStatus'], ErrorCodes.CODE_TOKEN_ERROR.value)
        self.assertEqual(result['info'], 'token_expired')
        self.assertIsNone(result['data'])

    def test_admin_revoke_all_sessions(self):
        from compat import ErrorCodes
        from db_helper import dbhelper
        from model.enums import EventType
        tokens = [self.sign_in().get_json()['data']['token'] for _ in range(2)]
        response = self.client.post('/_admin_/auth/revokeAll',
                                    headers=self.INGRESS)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {'revoked': 2})
        for token in tokens:
            response = self.client.post('/v1/Device/devList',
                                        json=self.envelope({}),
                                        headers={'Authorization': f'Basic {token}'})
            self.assertEqual(response.get_json()['apiStatus'],
                             ErrorCodes.CODE_TOKEN_ERROR.value)
        # HTTP-only scope: the MQTT key is unchanged.
        self.assertEqual(dbhelper.get_user_by_id(int(self.user_id)).mqtt_key,
                         self.mqtt_key)
        events = dbhelper.get_events(event_type=EventType.USER_TOKENS_REVOKED)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].user_id, self.user_id)
        # Admin authentication is still enforced.
        client = self.app.test_client()
        response = client.post('/_admin_/auth/revokeAll')
        self.assertEqual(response.status_code, 403)

    def test_admin_events_epoch_filters_are_utc(self):
        from db_helper import dbhelper
        from model.enums import EventType
        event = dbhelper.store_event(
            EventType.USER_LOGIN_SUCCESS, details='UTC regression check')
        self.assertIsNotNone(event.timestamp.tzinfo)
        self.assertEqual(event.timestamp.utcoffset(), timedelta(0))

        response = self.client.get('/_admin_/events?fromTimestamp=0')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()[0]['eventId'], event.event_id)

        after = int(event.timestamp.timestamp()) + 1
        response = self.client.get(
            f'/_admin_/events?fromTimestamp={after}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_login_rate_limit_returns_429(self):
        for _ in range(5):
            response = self.client.post('/v1/Auth/signIn', json=self.envelope({
                'email': 'test@example.com', 'password': 'wrong-password'}))
            self.assertEqual(response.status_code, 200)
        response = self.client.post('/v1/Auth/signIn', json=self.envelope({
            'email': 'test@example.com', 'password': 'wrong-password'}))
        self.assertEqual(response.status_code, 429)
        self.assertIn('Retry-After', response.headers)

    def test_missing_token_returns_token_error(self):
        from compat import ErrorCodes
        response = self.client.post('/v1/Device/devList', json=self.envelope({}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['apiStatus'], ErrorCodes.CODE_TOKEN_ERROR.value)
        self.assertEqual(response.get_json()['info'], 'token_invalid')

    def test_mqtt_app_auth_accepts_valid_and_denies_invalid_password(self):
        password = hashlib.md5(f'{self.user_id}{self.mqtt_key}'.encode()).hexdigest()
        for supplied, status, body in ((password, 200, b'ok'), ('wrong', 403, b'ko')):
            with self.subTest(status=status):
                response = self.client.post('/_devs_/auth', json={
                    'username': self.user_id, 'password': supplied, 'clientid': 'app:test'})
                self.assertEqual((response.status_code, response.data), (status, body))

    def test_invalid_mqtt_json_is_denied(self):
        for kwargs in ({'data': 'not json'}, {'json': []},
                       {'data': '{', 'content_type': 'application/json'}):
            with self.subTest(kwargs=kwargs):
                response = self.client.post('/_devs_/auth', **kwargs)
                self.assertEqual((response.status_code, response.data), (403, b'ko'))

    def test_mqtt_acl_json(self):
        from db_helper import dbhelper
        mac, uuid = 'AA:BB:CC:DD:EE:10', 'acldeviceuuid'
        dbhelper.associate_user_device(self.user.user_id, mac=mac, uuid=uuid,
                                       device_client_id='client')

        def acl(username, topic, acc, clientid):
            response = self.client.post('/_devs_/acl', json={
                'username': username, 'topic': topic, 'acc': acc,
                'clientid': clientid})
            return response.status_code, response.data

        self.assertEqual(acl(mac, f'/appliance/{uuid}/publish', 2,
                             f'fmware:{uuid}_0'), (200, b'ok'))
        self.assertEqual(acl(mac, f'/appliance/{uuid}/subscribe', 1,
                             f'fmware:{uuid}_0'), (200, b'ok'))
        # Unsubscribe checks use acc=8 and must follow the read policy.
        self.assertEqual(acl(mac, f'/appliance/{uuid}/subscribe', 8,
                             f'fmware:{uuid}_0'), (200, b'ok'))
        # Devices publish System.All/agent messages to /_agent.
        self.assertEqual(acl(mac, '/_agent', 2, f'fmware:{uuid}_0'), (200, b'ok'))
        # Devices answer commands on the app response topic; only the owner's
        # app topics are accepted.
        self.assertEqual(acl(mac, f'/app/{self.user_id}-testappid/subscribe', 2,
                             f'fmware:{uuid}_0'), (200, b'ok'))
        self.assertEqual(acl(mac, f'/app/{self.user_id}/subscribe', 2,
                             f'fmware:{uuid}_0'), (200, b'ok'))
        self.assertEqual(acl(mac, '/app/otheruser-testappid/subscribe', 2,
                             f'fmware:{uuid}_0'), (403, b'ko'))
        self.assertEqual(acl(mac, '/appliance/otheruuid/publish', 2,
                             f'fmware:{uuid}_0'), (403, b'ko'))
        self.assertEqual(acl(mac, f'/appliance/{uuid}/publish', 2,
                             'fmware:otheruuid_0'), (403, b'ko'))

        self.assertEqual(acl(self.user_id, f'/app/{self.user_id}/subscribe', 1,
                             f'app:{self.user_id}'), (200, b'ok'))
        # meross_iot also subscribes to its per-app command-response topic.
        self.assertEqual(acl(self.user_id, f'/app/{self.user_id}-testappid/subscribe', 1,
                             f'app:testappid'), (200, b'ok'))
        self.assertEqual(acl(self.user_id, '/app/otheruser-testappid/subscribe', 1,
                             'app:testappid'), (403, b'ko'))
        self.assertEqual(acl(self.user_id, f'/appliance/{uuid}/subscribe', 2,
                             f'app:{self.user_id}'), (200, b'ok'))
        self.assertEqual(acl(self.user_id, '/appliance/otheruuid/subscribe', 2,
                             f'app:{self.user_id}'), (403, b'ko'))

        self.assertEqual(acl('_agent', '/appliance/+/publish', 1, 'broker'),
                         (200, b'ok'))
        # Delivery checks use concrete topics, not the wildcard filter.
        self.assertEqual(acl('_agent', f'/appliance/{uuid}/subscribe', 1, 'broker'),
                         (200, b'ok'))
        self.assertEqual(acl('_agent', f'/appliance/{uuid}/publish', 1, 'broker'),
                         (200, b'ok'))
        self.assertEqual(acl('_agent', '#', 1, 'broker'), (200, b'ok'))
        self.assertEqual(acl('_agent', '/custom/topic', 1, 'broker'),
                         (200, b'ok'))
        self.assertEqual(acl('_agent', '/_nat_/test-id', 1, 'broker'),
                         (200, b'ok'))

    def test_restrict_agent_writes_blocks_only_devices(self):
        from db_helper import dbhelper
        mac, uuid = 'AA:BB:CC:DD:EE:11', 'restrictagentuuid'
        dbhelper.associate_user_device(self.user.user_id, mac=mac, uuid=uuid,
                                       device_client_id='client')

        def acl(topic, acc, clientid, username=mac):
            response = self.client.post('/_devs_/acl', json={
                'username': username, 'topic': topic, 'acc': acc,
                'clientid': clientid})
            return response.status_code, response.data

        with patch.dict(os.environ, {"RESTRICT_AGENT_WRITES": "false"}):
            self.assertEqual(
                acl('/_agent', 2, f'fmware:{uuid}_0'), (200, b'ok'))
        with patch.dict(os.environ, {"RESTRICT_AGENT_WRITES": "true"}):
            self.assertEqual(
                acl('/_agent', 2, f'fmware:{uuid}_0'), (403, b'ko'))
            self.assertEqual(
                acl(f'/appliance/{uuid}/publish', 2, f'fmware:{uuid}_0'),
                (200, b'ok'))
            # The agent account and app accounts are not device accounts.
            self.assertEqual(
                acl('/_agent', 2, 'broker', '_agent'), (200, b'ok'))
            self.assertEqual(
                acl(f'/app/{self.user_id}/subscribe', 1,
                    f'app:{self.user_id}', self.user_id), (200, b'ok'))
        with patch.dict(os.environ, {"RESTRICT_AGENT_WRITES": "maybe"}):
            self.assertEqual(
                acl('/_agent', 2, f'fmware:{uuid}_0'), (200, b'ok'))

    def test_admin_api_rejects_requests_without_local_auth(self):
        client = self.app.test_client()
        for path in ('/_admin_/devices', '/_admin_/services'):
            response = client.get(path)
            self.assertEqual(response.status_code, 403)
        response = client.post('/_admin_/agent/rotate-secret')
        self.assertEqual(response.status_code, 403)

    def test_admin_rejects_unsafe_requests_without_the_xhr_marker(self):
        client = self.app.test_client()
        client.environ_base['HTTP_X_ADMIN_AUTH'] = 'local-ingress'
        response = client.post('/_admin_/agent/rotate-secret')
        self.assertEqual(response.status_code, 403)
        response = client.get('/_admin_/devices')
        self.assertEqual(response.status_code, 200)

    def test_admin_can_rotate_the_user_mqtt_key(self):
        from db_helper import dbhelper
        before = dbhelper.get_user_by_id(int(self.user_id)).mqtt_key
        response = self.client.post(
            f'/_admin_/users/{self.user_id}/rotate-mqtt-key',
            json={"confirm": "ROTATE"}, headers=self.INGRESS)
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertNotEqual(result["mqtt_key"], before)
        self.assertEqual(
            dbhelper.get_user_by_id(int(self.user_id)).mqtt_key,
            result["mqtt_key"])
        self.assertIn("paired again", result["warning"])

    def test_mqtt_key_rotation_requires_explicit_confirmation(self):
        response = self.client.post(
            f'/_admin_/users/{self.user_id}/rotate-mqtt-key',
            json={"confirm": "no"}, headers=self.INGRESS)
        self.assertEqual(response.status_code, 400)

    def test_admin_can_rotate_agent_secret(self):
        with patch('blueprints.admin.rotate_auth') as rotate, \
                patch('blueprints.admin.service_manager.stop_service',
                      return_value=(0, '')), \
                patch('blueprints.admin.service_manager.restart_service',
                      return_value=(0, '')), \
                patch('blueprints.admin.service_manager.start_service',
                      return_value=(0, '')):
            response = self.client.post(
                '/_admin_/agent/rotate-secret', headers=self.INGRESS)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()['ok'])
        rotate.assert_called_once_with(
            "/data/agent.secret",
            "/data/auth/auth.pw",
            "/data/auth/auth.acl",
        )

    def test_admin_rotation_stops_when_agent_cannot_stop(self):
        with patch('blueprints.admin.rotate_auth') as rotate, \
                patch('blueprints.admin.service_manager.stop_service',
                      return_value=(1, 'stop failed')):
            response = self.client.post(
                '/_admin_/agent/rotate-secret', headers=self.INGRESS)
        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.get_json()['ok'])
        rotate.assert_not_called()

    def test_admin_rotation_reports_mqtt_restart_failure(self):
        with patch('blueprints.admin.rotate_auth'), \
                patch('blueprints.admin.service_manager.stop_service',
                      return_value=(0, '')), \
                patch('blueprints.admin.service_manager.restart_service',
                      return_value=(1, 'mqtt failed')), \
                patch('blueprints.admin.service_manager.start_service') as start:
            response = self.client.post(
                '/_admin_/agent/rotate-secret', headers=self.INGRESS)
        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.get_json()['ok'])
        start.assert_not_called()

    def test_admin_rotation_reports_agent_start_failure(self):
        with patch('blueprints.admin.rotate_auth'), \
                patch('blueprints.admin.service_manager.stop_service',
                      return_value=(0, '')), \
                patch('blueprints.admin.service_manager.restart_service',
                      return_value=(0, '')), \
                patch('blueprints.admin.service_manager.start_service',
                      return_value=(1, 'agent failed')):
            response = self.client.post(
                '/_admin_/agent/rotate-secret', headers=self.INGRESS)
        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.get_json()['ok'])

    def test_admin_configuration_is_local_only(self):
        with patch('blueprints.admin.service_manager.restart_service'):
            response = self.client.put('/_admin_/configuration', json={
                'email': 'local-user',
                'password': 'local-secret',
                'enableMerossLink': True,
            }, headers=self.INGRESS)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['email'], 'local-user')

        from db_helper import dbhelper
        self.assertFalse(dbhelper.get_configuration().enable_meross_link)
        configuration = self.client.get('/_admin_/configuration', headers=self.INGRESS).get_json()
        self.assertFalse(configuration['enableMerossLink'])

        login = self.envelope({'email': 'local-user', 'password': 'local-secret'})
        response = self.client.post('/v1/Auth/signIn', json=login)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['apiStatus'], 0)

    def test_service_log_status_classification(self):
        from s6 import ServiceInfo
        self.assertEqual(ServiceInfo.log_status_from_lines([]), 'empty')
        self.assertEqual(ServiceInfo.log_status_from_lines(['INFO: ok']), 'ok')
        self.assertEqual(ServiceInfo.log_status_from_lines(['WARNING: slow']), 'warning')
        self.assertEqual(ServiceInfo.log_status_from_lines(['ERROR: failed']), 'error')
        self.assertEqual(
            ServiceInfo.log_status_from_lines(['WARNING: slow', 'ERROR: failed']),
            'error')

    def test_devlist_returns_integer_bind_time(self):
        from db_helper import dbhelper
        dbhelper.associate_user_device(
            self.user.user_id, mac='AA:BB:CC:DD:EE:20',
            uuid='bindtimedevice', device_client_id='client')
        token = self.sign_in().get_json()['data']['token']
        response = self.client.post(
            '/v1/Device/devList', json=self.envelope({}),
            headers={'Authorization': f'Basic {token}'})
        devices = response.get_json()['data']
        self.assertEqual(len(devices), 1)
        self.assertIsInstance(devices[0]['bindTime'], int)

    def test_profiles_revision_requires_auth_and_returns_bundled_revision(self):
        response = self.client.post('/v1/Device/profiles/rev', json=self.envelope({}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['info'], 'token_invalid')

        token = self.sign_in().get_json()['data']['token']
        response = self.client.post(
            '/v1/Device/profiles/rev', json=self.envelope({}),
            headers={'Authorization': f'Basic {token}'})
        result = response.get_json()['data']
        self.assertEqual(response.get_json()['apiStatus'], 0)
        self.assertEqual(result['schema_version'], 2)
        self.assertEqual(result['count'], 42)
        self.assertEqual(len(result['revision']), 64)
        assert_contract('profiles_rev.json', result)

    def test_profiles_catalog_is_served(self):
        import profile_signing

        token = self.sign_in().get_json()['data']['token']
        with tempfile.TemporaryDirectory() as directory:
            key = str(Path(directory) / "signing.key")
            pub = str(Path(directory) / "signing.pub")
            with patch.multiple(
                    profile_signing, KEY_PATH=key, PUB_PATH=pub):
                response = self.client.post(
                    '/v1/Device/profiles', json=self.envelope({}),
                    headers={'Authorization': f'Basic {token}'})
        result = response.get_json()['data']
        self.assertEqual(response.get_json()['apiStatus'], 0)
        ids = sorted(item['id'] for item in result['profiles'])
        self.assertEqual(ids, [
            'meross.em', 'meross.garage', 'meross.garage.v4', 'meross.garage.v4s', 'meross.hp110',
            'meross.map100', 'meross.mfc', 'meross.mod', 'meross.mrs', 'meross.mrs100',
            'meross.mrs100.v4', 'meross.mrs100.v4s', 'meross.ms600', 'meross.msh300',
            'meross.msh300.v4', 'meross.msh300.v4s', 'meross.msl', 'meross.msl120',
            'meross.msl610', 'meross.msl610.v4', 'meross.msl610.v4s', 'meross.mss',
            'meross.mss.optional', 'meross.mss.v4s', 'meross.mss110.v4', 'meross.mss110.v4s', 'meross.mss305',
            'meross.mss305.v4', 'meross.mss305.v4s', 'meross.mss310', 'meross.mss310.v4',
            'meross.mss310.v4s', 'meross.mss425', 'meross.mss425f', 'meross.mss5', 'meross.msxh0', 'meross.mts200',
            'meross.mts200.v4', 'meross.mts200.v4s', 'meross.mts300', 'meross.mts300.v4',
            'meross.mts300.v4s',
        ])
        for item in result['profiles']:
            self.assertEqual(item['source'], 'bundled')
        assert_contract('profiles.json', result)

    def test_contract_fixtures_are_valid(self):
        for name in ('signin', 'devlist', 'profiles_rev', 'profiles',
                     'pubkey', 'roller_shutter_config'):
            fixture = json.loads(
                (CONTRACTS / "fixtures" / f"{name}.json").read_text(
                    encoding="utf-8"))
            assert_contract(f"{name}.json", fixture)

    def test_roller_shutter_config_requires_auth(self):
        response = self.client.post(
            '/v1/Device/rollerShutterConfig', json=self.envelope({}))

        self.assertEqual(response.get_json()['info'], 'token_invalid')

    def test_roller_shutter_config_is_scoped_to_the_account(self):
        from db_helper import dbhelper
        dbhelper.associate_user_device(
            self.user.user_id, mac='AA:BB:CC:DD:EE:10',
            uuid='shutter-1', device_client_id='client')
        dbhelper.set_roller_shutter_config('shutter-1', {
            'channel': 0, 'signalOpen': 45000, 'signalClose': 50000})
        dbhelper.set_roller_shutter_status('shutter-1', {
            'position': [{'channel': 0, 'position': 40, 'state': 1}]})
        dbhelper.set_roller_shutter_adjust('shutter-1', {
            'adjust': [{'channel': 0, 'value': 2}]})
        dbhelper.associate_user_device(
            self.user.user_id, mac='AA:BB:CC:DD:EE:11',
            uuid='without-config', device_client_id='client')

        other = dbhelper.add_update_user(
            email='shutter-other@example.com', password='other-password',
            user_id=2, user_key='ffeeddccbbaa99887766554433221100')
        dbhelper.associate_user_device(
            other.user_id, mac='AA:BB:CC:DD:EE:12',
            uuid='other-shutter', device_client_id='client')
        dbhelper.set_roller_shutter_config('other-shutter', {
            'channel': 0, 'signalOpen': 1000, 'signalClose': 2000})

        token = self.sign_in().get_json()['data']['token']
        response = self.client.post(
            '/v1/Device/rollerShutterConfig', json=self.envelope({}),
            headers={'Authorization': f'Basic {token}'})

        result = response.get_json()['data']
        assert_contract('roller_shutter_config.json', result)
        self.assertEqual(set(result), {'shutter-1'})
        entry = result['shutter-1']
        self.assertEqual(entry['config'][0]['channel'], 0)
        self.assertEqual(entry['config'][0]['signalOpen'], 45000)
        self.assertEqual(entry['position'],
                         [{'channel': 0, 'position': 40, 'state': 1}])
        self.assertEqual(entry['adjust'][0]['channel'], 0)
        self.assertNotIn('other-shutter', result)
        self.assertNotIn('without-config', result)

    def test_profiles_public_key_endpoint(self):
        import profile_signing

        response = self.client.post(
            '/v1/Device/profiles/pubkey', json=self.envelope({}))
        self.assertEqual(response.get_json()['info'], 'token_invalid')

        with tempfile.TemporaryDirectory() as directory:
            key = str(Path(directory) / "signing.key")
            pub = str(Path(directory) / "signing.pub")
            with patch.multiple(
                    profile_signing, KEY_PATH=key, PUB_PATH=pub):
                token = self.sign_in().get_json()['data']['token']
                response = self.client.post(
                    '/v1/Device/profiles/pubkey', json=self.envelope({}),
                    headers={'Authorization': f'Basic {token}'})

        result = response.get_json()['data']
        self.assertEqual(result['algorithm'], 'ed25519')
        self.assertTrue(result['public_key'].startswith(
            '-----BEGIN PUBLIC KEY-----'))
        self.assertEqual(len(result['fingerprint']), 64)
        assert_contract('pubkey.json', result)

    def test_admin_capture_lifecycle(self):
        import capture

        previous = capture._manager
        with tempfile.TemporaryDirectory() as directory:
            capture._manager = capture.CaptureManager(directory)
            try:
                started = self.client.post(
                    '/_admin_/capture/start',
                    json={'uuid': '0123456789abcdef0123456789abcdef',
                          'type': 'mrs100', 'duration_s': 0,
                          'max_bytes': 50_000_000},
                    headers=self.INGRESS)
                self.assertEqual(started.status_code, 200)
                self.assertIn('session_id', started.get_json())
                self.assertIsNone(started.get_json()['deadline'])
                self.assertEqual(started.get_json()['max_bytes'],
                                 50_000_000)

                status = self.client.get(
                    '/_admin_/capture/status', headers=self.INGRESS)
                self.assertTrue(status.get_json()['active'])

                draft = self.client.post(
                    '/_admin_/capture/draft', json={'type': 'mrs100'},
                    headers=self.INGRESS)
                self.assertEqual(draft.status_code, 200)
                self.assertEqual(draft.get_json()['namespaces'], 0)

                stopped = self.client.post(
                    '/_admin_/capture/stop', headers=self.INGRESS)
                self.assertFalse(stopped.get_json()['active'])
            finally:
                capture._manager = previous

    def test_admin_can_reload_profiles(self):
        response = self.client.post(
            '/_admin_/profiles/reload', headers=self.INGRESS)

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertIn("revision", result)
        self.assertGreaterEqual(result["count"], 1)
        self.assertEqual(set(result["diff"]), {"added", "removed", "changed"})

    def test_admin_can_forget_device(self):
        from db_helper import dbhelper
        dbhelper.associate_user_device(self.user.user_id, mac='AA:BB:CC:DD:EE:FF',
                                       uuid='test-device-uuid', device_client_id='client')
        response = self.client.delete('/_admin_/devices/test-device-uuid', headers=self.INGRESS)
        self.assertEqual(response.status_code, 204)
        self.assertIsNone(dbhelper.get_device_by_uuid('test-device-uuid'))
        self.assertTrue(dbhelper.is_device_revoked('AA:BB:CC:DD:EE:FF'))
        pending = [p for p in dbhelper.get_pending_unbinds()
                   if p.device_uuid == 'test-device-uuid']
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].user_id, int(self.user_id))
        response = self.client.delete('/_admin_/devices/test-device-uuid', headers=self.INGRESS)
        self.assertEqual(response.status_code, 400)

    def device_login(self, mac, uuid):
        digest = hashlib.md5(f'{mac}{self.mqtt_key}'.encode()).hexdigest()
        return self.client.post('/_devs_/auth', json={
            'username': mac, 'password': f'{self.user_id}_{digest}',
            'clientid': f'fmware:{uuid}_test'})

    def test_mqtt_custom_login_rate_limit_is_opt_in(self):
        from blueprints.devs import mqtt_login_rate_limiter
        account = "mqtt:test@example.com"
        for _ in range(6):
            response = self.client.post('/_devs_/auth', json={
                'username': 'test@example.com',
                'password': 'wrong-password',
                'clientid': 'not-a-meross-client',
            })
            self.assertEqual(response.status_code, 403)
        self.assertIsNone(
            mqtt_login_rate_limiter.check(account, 'test@example.com'))

    def test_mqtt_custom_login_is_rate_limited_when_enabled(self):
        from blueprints.devs import mqtt_login_rate_limiter
        account = "mqtt:test@example.com"
        with patch.dict(os.environ, {"MQTT_AUTH_RATE_LIMIT": "true"}):
            for _ in range(5):
                response = self.client.post('/_devs_/auth', json={
                    'username': 'test@example.com',
                    'password': 'wrong-password',
                    'clientid': 'not-a-meross-client',
                })
                self.assertEqual(response.status_code, 403)
            self.assertIsNotNone(
                mqtt_login_rate_limiter.check(account, 'test@example.com'))
            response = self.client.post('/_devs_/auth', json={
                'username': 'test@example.com',
                'password': 'wrong-password',
                'clientid': 'not-a-meross-client',
            })
            self.assertEqual(response.status_code, 403)

    def test_mqtt_device_login_is_never_rate_limited(self):
        from blueprints.devs import mqtt_login_rate_limiter
        mac, uuid = 'AA:BB:CC:DD:EE:01', 'aabbccddeeff00112233445566778899'
        with patch.dict(os.environ, {"MQTT_AUTH_RATE_LIMIT": "true"}):
            for _ in range(6):
                response = self.client.post('/_devs_/auth', json={
                    'username': mac,
                    'password': f'{self.user_id}_wrong',
                    'clientid': f'fmware:{uuid}_test',
                })
                self.assertEqual(response.status_code, 403)
        self.assertIsNone(
            mqtt_login_rate_limiter.check(f"mqtt:device:{mac}", f"device:{mac}"))

    def test_mqtt_app_login_rate_limit_when_enabled(self):
        from blueprints.devs import mqtt_login_rate_limiter
        account = f"mqtt:app:{self.user_id}"
        with patch.dict(os.environ, {"MQTT_AUTH_RATE_LIMIT": "true"}):
            for _ in range(5):
                response = self.client.post('/_devs_/auth', json={
                    'username': self.user_id,
                    'password': '0' * 32,
                    'clientid': f'app:{self.user_id}',
                })
                self.assertEqual(response.status_code, 403)
            self.assertIsNotNone(mqtt_login_rate_limiter.check(
                account, f"app:{self.user_id}"))

    def test_forgotten_device_is_revoked_until_claimed(self):
        from db_helper import dbhelper
        mac, uuid = 'AA:BB:CC:DD:EE:FF', 'aabbccddeeff00112233445566778899'
        dbhelper.associate_user_device(self.user.user_id, mac=mac, uuid=uuid,
                                       device_client_id='client')
        self.assertEqual((self.device_login(mac, uuid).status_code,
                          self.device_login(mac, uuid).data), (200, b'ok'))

        token = self.sign_in().get_json()['data']['token']
        headers = {'Authorization': f'Basic {token}'}
        response = self.client.post(
            '/v1/Device/delete', json=self.envelope({'uuid': uuid}), headers=headers)
        self.assertEqual(response.get_json()['apiStatus'], 0)
        self.assertTrue(dbhelper.is_device_revoked(mac))

        # The device still holds its credentials, so the login must be refused
        # even though no user/device row points at it anymore.
        self.assertEqual(self.device_login(mac, uuid).status_code, 403)

        # Re-pairing claims the MAC again, which lifts the revocation.
        response = self.client.post(
            '/v1/Device/claim', json=self.envelope({'mac': mac}), headers=headers)
        self.assertEqual(response.get_json()['apiStatus'], 0)
        self.assertFalse(dbhelper.is_device_revoked(mac))
        relogin = self.device_login(mac, uuid)
        self.assertEqual((relogin.status_code, relogin.data), (200, b'ok'))
        # Same UUID: HA keeps the entity identity after forget/re-pair.
        self.assertIsNotNone(dbhelper.get_device_by_uuid(uuid))

    def test_claim_refuses_a_device_owned_by_another_account(self):
        from db_helper import dbhelper
        mac, uuid = 'AA:BB:CC:DD:EE:99', 'aabbccddeeff00112233445566778899'
        other = dbhelper.add_update_user(
            email='other@example.com', password='other-password',
            user_id=2, user_key='otherkey0123456789abcdef01234567')
        dbhelper.associate_user_device(other.user_id, mac=mac, uuid=uuid,
                                       device_client_id='other-client')
        dbhelper.revoke_device(mac)
        token = self.sign_in().get_json()['data']['token']
        response = self.client.post(
            '/v1/Device/claim', json=self.envelope({'mac': mac}),
            headers={'Authorization': f'Basic {token}'})
        self.assertEqual(response.status_code, 400)
        self.assertTrue(dbhelper.is_device_revoked(mac))

    def test_authenticated_user_can_forget_owned_device(self):
        from db_helper import dbhelper
        dbhelper.associate_user_device(self.user.user_id, mac='AA:BB:CC:DD:EE:FF',
                                       uuid='owned-device', device_client_id='client')
        token = self.sign_in().get_json()['data']['token']
        response = self.client.post(
            '/v1/Device/delete', json=self.envelope({'uuid': 'owned-device'}),
            headers={'Authorization': f'Basic {token}'})
        self.assertEqual(response.get_json()['apiStatus'], 0)
        self.assertIsNone(dbhelper.get_device_by_uuid('owned-device'))
        self.assertEqual([p.device_uuid for p in dbhelper.get_pending_unbinds()],
                         ['owned-device'])

        other = dbhelper.add_update_user(
            email='other@example.com', password='other-password',
            user_id=2, user_key='ffeeddccbbaa99887766554433221100')
        dbhelper.associate_user_device(other.user_id, mac='AA:BB:CC:DD:EE:00',
                                       uuid='not-owned', device_client_id='client')
        token = self.sign_in().get_json()['data']['token']
        # The token belongs to user 1; a device owned by user 2 must be refused.
        self.assertNotEqual(2, self.user.user_id)
        response = self.client.post(
            '/v1/Device/delete', json=self.envelope({'uuid': 'not-owned'}),
            headers={'Authorization': f'Basic {token}'})
        self.assertNotEqual(response.get_json()['apiStatus'], 0)
        self.assertIsNotNone(dbhelper.get_device_by_uuid('not-owned'))
        self.assertEqual([p.device_uuid for p in dbhelper.get_pending_unbinds()],
                         ['owned-device'])

    def test_authenticated_user_can_rename_owned_device(self):
        from db_helper import dbhelper
        dbhelper.associate_user_device(self.user.user_id, mac='AA:BB:CC:DD:EE:01',
                                       uuid='rename-device-uuid', device_client_id='client')
        token = self.sign_in().get_json()['data']['token']
        headers = {'Authorization': f'Basic {token}'}

        response = self.client.post(
            '/v1/Device/name',
            json=self.envelope({'uuid': 'rename-device-uuid', 'name': '  Volet salon  '}),
            headers=headers)
        self.assertEqual(response.get_json()['apiStatus'], 0)
        self.assertEqual(dbhelper.get_device_by_uuid('rename-device-uuid').dev_name,
                         'Volet salon')

        response = self.client.post(
            '/v1/Device/name',
            json=self.envelope({'uuid': 'rename-device-uuid', 'name': '   '}),
            headers=headers)
        self.assertNotEqual(response.get_json()['apiStatus'], 0)

        # Same name on the same device is allowed; another device cannot take it.
        response = self.client.post(
            '/v1/Device/name',
            json=self.envelope({'uuid': 'rename-device-uuid', 'name': 'Volet salon'}),
            headers=headers)
        self.assertEqual(response.get_json()['apiStatus'], 0)

        dbhelper.associate_user_device(self.user.user_id, mac='AA:BB:CC:DD:EE:03',
                                       uuid='rename-device-two', device_client_id='client')
        second = dbhelper.get_device_by_uuid('rename-device-two')
        second.dev_name = 'Volet cuisine'
        dbhelper.update_device(second)

        response = self.client.post(
            '/v1/Device/name',
            json=self.envelope({'uuid': 'rename-device-uuid', 'name': 'volet cuisine'}),
            headers=headers)
        self.assertNotEqual(response.get_json()['apiStatus'], 0)
        self.assertEqual(dbhelper.get_device_by_uuid('rename-device-uuid').dev_name,
                         'Volet salon')

        # The Web UI rename path enforces the same uniqueness rule.
        from compat import OnlineStatus
        dbhelper.update_device_status('rename-device-uuid', OnlineStatus.UNKNOWN)
        response = self.client.put('/_admin_/devices/rename-device-uuid',
                                   json={'dev_name': 'Volet cuisine'}, headers=self.INGRESS)
        self.assertEqual(response.status_code, 400)
        response = self.client.put('/_admin_/devices/rename-device-uuid',
                                   json={'dev_name': 'Volet salon'}, headers=self.INGRESS)
        self.assertEqual(response.status_code, 200)

        other = dbhelper.add_update_user(
            email='rename-other@example.com', password='other-password',
            user_id=2, user_key='ffeeddccbbaa99887766554433221100')
        dbhelper.associate_user_device(other.user_id, mac='AA:BB:CC:DD:EE:02',
                                       uuid='rename-other-device', device_client_id='client')
        response = self.client.post(
            '/v1/Device/name',
            json=self.envelope({'uuid': 'rename-other-device', 'name': 'Not mine'}),
            headers=headers)
        self.assertNotEqual(response.get_json()['apiStatus'], 0)
        self.assertIsNone(dbhelper.get_device_by_uuid('rename-other-device').dev_name)

    def test_admin_is_restricted_by_nginx_and_cors_is_restricted(self):
        # nginx enforces the Supervisor-only network restriction; the backend
        # must not depend on ingress headers, which broke the panel in alpha82.
        response = self.client.get('/_admin_/devices', headers={
            'Origin': 'http://localhost'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])
        self.assertNotIn('Access-Control-Allow-Origin', response.headers)

        response = self.client.options('/v1/Auth/signIn', headers={
            'Origin': 'http://localhost', 'Access-Control-Request-Method': 'POST',
            'Access-Control-Request-Headers': 'Content-Type'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('Access-Control-Allow-Origin', response.headers)

    def test_legacy_double_hashed_password_is_upgraded(self):
        from db_helper import dbhelper
        from utilities import is_argon2_hash, verify_password

        self.database.db_session.remove()
        user = dbhelper.get_user_by_email('test@example.com')
        salt = user.salt
        effective = hashlib.md5(b'test-password').hexdigest()
        user.password = hashlib.sha256(
            f"{salt}{hashlib.md5(effective.encode()).hexdigest()}".encode()).hexdigest()
        dbhelper._s.add(user)
        dbhelper._s.commit()

        response = self.sign_in()
        self.assertEqual(response.get_json()['apiStatus'], 0)

        self.database.db_session.remove()
        upgraded = dbhelper.get_user_by_email('test@example.com').password
        self.assertTrue(is_argon2_hash(upgraded))
        self.assertTrue(verify_password(upgraded, effective))

    def test_database_reinitialization_preserves_account(self):
        self.database.db_session.remove()
        self.database.engine.dispose()
        self.database.init_db()
        self.assertEqual(self.sign_in().get_json()['apiStatus'], 0)

    def test_service_log_redaction_query(self):
        raw = [
            "device mss310test00000000000000000000h1 topic /app/12345/subscribe\n",
            "ip 192.168.1.25 mail user@example.com\n",
            'payload {"sign":"0123456789abcdef"}\n',
        ]
        with patch('blueprints.admin.service_manager.get_log', return_value=raw):
            default = self.client.get('/_admin_/services/MQTT%20Service/log')
            plain = self.client.get(
                '/_admin_/services/MQTT%20Service/log?redacted=0')
            redacted = self.client.get(
                '/_admin_/services/MQTT%20Service/log?redacted=1')
        self.assertEqual(plain.get_json(), raw)
        self.assertNotEqual(default.get_json(), raw)
        self.assertNotIn('192.168.1.25', ''.join(default.get_json()))
        self.assertEqual(redacted.status_code, 200)
        output = ''.join(redacted.get_json())
        self.assertNotIn('mss310test00000000000000000000h1', output)
        self.assertNotIn('/app/12345/', output)
        self.assertNotIn('192.168.1.25', output)
        self.assertNotIn('user@example.com', output)
        self.assertNotIn('0123456789abcdef', output)
        self.assertIn('uuid-', output)
        self.assertIn('user-', output)
    def test_service_log_full_query_returns_complete_log(self):
        raw = [f"line {index}\n" for index in range(150)]
        with patch('blueprints.admin.service_manager.get_log',
                   return_value=raw) as get_log:
            response = self.client.get(
                '/_admin_/services/MQTT%20Service/log?full=1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()), 150)
        get_log.assert_called_once_with('MQTT Service', tail=None)



if __name__ == '__main__':
    unittest.main()