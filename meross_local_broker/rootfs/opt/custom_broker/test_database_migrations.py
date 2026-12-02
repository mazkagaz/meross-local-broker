# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
"""Compatibility tests for SQLite databases created before the 2.x migration."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sqlalchemy import create_engine, text


class LegacyDatabaseMigrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import database
        import model.db_models  # noqa: F401  (populate Base.metadata)

        cls.database = database
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.engine = create_engine(
            f"sqlite:///{Path(temporary.name) / 'legacy.db'}")
        cls.addClassCleanup(cls.engine.dispose)

        original_bind = database.db_session.session_factory.kw['bind']
        database.db_session.remove()
        database.db_session.configure(bind=cls.engine)
        cls.addClassCleanup(database.db_session.configure, bind=original_bind)
        cls.addClassCleanup(database.db_session.remove)
        engine_patch = mock.patch.object(database, "engine", cls.engine)
        engine_patch.start()
        cls.addClassCleanup(engine_patch.stop)

    def setUp(self):
        self.database.db_session.remove()
        self.database.Base.metadata.drop_all(bind=self.engine)
        with self.engine.begin() as conn:
            # Shape of the users table before the password_upgraded column.
            conn.execute(text(
                "CREATE TABLE users ("
                "user_id INTEGER NOT NULL PRIMARY KEY, "
                "email VARCHAR(64), salt VARCHAR(64), "
                "password VARCHAR(255), mqtt_key VARCHAR(64))"))
            conn.execute(text(
                "INSERT INTO users (user_id, email, salt, password, mqtt_key) "
                "VALUES (1, 'legacy@example.test', 'salt', 'hash', 'legacy-key')"))
            # Plaintext-token table used before the hashed-session migration.
            conn.execute(text(
                "CREATE TABLE user_tokens ("
                "token VARCHAR(32) PRIMARY KEY, user_id VARCHAR)"))
            conn.execute(text(
                "INSERT INTO user_tokens (token, user_id) "
                "VALUES ('legacy-token', '1')"))

    def test_init_db_upgrades_a_legacy_schema_and_keeps_the_user(self):
        self.database.init_db()

        with self.engine.begin() as conn:
            user_columns = {row[1] for row in conn.execute(
                text('SELECT * FROM pragma_table_info("users")'))}
            self.assertIn('password_upgraded', user_columns)

            user = conn.execute(text(
                "SELECT email, mqtt_key, password_upgraded FROM users "
                "WHERE user_id = 1")).mappings().one()
            self.assertEqual(user['email'], 'legacy@example.test')
            self.assertEqual(user['mqtt_key'], 'legacy-key')
            self.assertEqual(user['password_upgraded'], 0)

            token_columns = {row[1] for row in conn.execute(
                text('SELECT * FROM pragma_table_info("user_tokens")'))}
            self.assertIn('token_hash', token_columns)
            self.assertNotIn('token', token_columns)
            self.assertEqual(
                conn.execute(text('SELECT COUNT(*) FROM user_tokens')).scalar(),
                0)

            tables = {row[0] for row in conn.execute(text(
                "SELECT name FROM sqlite_master WHERE type = 'table'"))}
            self.assertIn('devices', tables)
            self.assertNotIn('alembic_version', tables)


if __name__ == "__main__":
    unittest.main()
