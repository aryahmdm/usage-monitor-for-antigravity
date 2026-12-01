"""
API Client Tests (Local-Only Mode)
==================================

Unit tests verifying that usage_monitor_for_antigravity.api operates strictly
locally (read-only SQLite telemetry + google_accounts.json) without touching
Google OAuth credentials or making outbound HTTP/RPC calls.
"""
from __future__ import annotations

import datetime
import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from usage_monitor_for_antigravity import api
from usage_monitor_for_antigravity.i18n import LOCALE_DIR

EN = json.loads((LOCALE_DIR / 'en.json').read_text(encoding='utf-8'))


def _create_summary_db(db_path: Path, rows: list[tuple[int, str]]) -> None:
    """Create a minimal conversation_summaries.db for testing."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            'CREATE TABLE conversation_summaries (id INTEGER PRIMARY KEY, step_count INTEGER, last_modified_time TEXT)'
        )
        for idx, (steps, modified) in enumerate(rows, start=1):
            conn.execute(
                'INSERT INTO conversation_summaries (id, step_count, last_modified_time) VALUES (?, ?, ?)',
                (idx, steps, modified),
            )
        conn.commit()
    finally:
        conn.close()


class TestLocalOnlyCompliance(unittest.TestCase):
    """Verify network/OAuth endpoints are disabled."""

    def test_network_urls_disabled(self):
        self.assertEqual(api.API_URL_USAGE, '')
        self.assertEqual(api.API_URL_PROFILE, '')
        self.assertEqual(api.API_URL_PREPAID_CREDITS, '')

    def test_oauth_refresh_disabled(self):
        self.assertFalse(api.refresh_google_oauth_token())

    def test_prepaid_credits_returns_none(self):
        self.assertIsNone(api.fetch_prepaid_credits('any-uuid'))


class TestLocalSessionAndProfile(unittest.TestCase):
    """Tests for read_access_token(), api_headers(), and fetch_profile()."""

    def test_missing_local_files_returns_none(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(api, 'ANTIGRAVITY_CONFIG_DIR', root), \
                 patch.object(api, 'ANTIGRAVITY_CREDENTIALS', root / 'google_accounts.json'):
                self.assertIsNone(api.read_access_token())
                self.assertEqual(api.api_headers(), {})
                self.assertIsNone(api.fetch_profile())

    def test_reads_active_email_from_google_accounts(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            accounts = root / 'google_accounts.json'
            accounts.write_text(json.dumps({'active': 'dev@example.com'}), encoding='utf-8')
            with patch.object(api, 'ANTIGRAVITY_CONFIG_DIR', root), \
                 patch.object(api, 'ANTIGRAVITY_CREDENTIALS', accounts):
                self.assertEqual(api.read_access_token(), 'local-account:dev@example.com')
                self.assertEqual(api.api_headers(), {'X-Local-Mode': '1'})
                profile = api.fetch_profile()
                self.assertIsNotNone(profile)
                assert profile is not None
                self.assertEqual(profile['email'], 'dev@example.com')
                self.assertEqual(profile['account']['uuid'], 'dev@example.com')

    def test_malformed_accounts_json_handled_gracefully(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            accounts = root / 'google_accounts.json'
            accounts.write_text('{bad json', encoding='utf-8')
            with patch.object(api, 'ANTIGRAVITY_CONFIG_DIR', root), \
                 patch.object(api, 'ANTIGRAVITY_CREDENTIALS', accounts):
                self.assertIsNone(api.read_access_token())


@patch('usage_monitor_for_antigravity.api.T', EN)
class TestFetchUsageLocal(unittest.TestCase):
    """Tests for fetch_usage() in local-only mode."""

    def test_no_local_data_returns_error(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(api, 'ANTIGRAVITY_CONFIG_DIR', root), \
                 patch.object(api, 'ANTIGRAVITY_CREDENTIALS', root / 'google_accounts.json'):
                result = api.fetch_usage()
                self.assertIn('error', result)

    def test_reads_sqlite_telemetry_readonly(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            today_iso = datetime.date.today().isoformat() + 'T10:00:00Z'
            db_path = root / 'antigravity-cli' / 'conversation_summaries.db'
            _create_summary_db(db_path, [(20, today_iso), (30, '2020-01-01T00:00:00Z')])

            with patch.object(api, 'ANTIGRAVITY_CONFIG_DIR', root), \
                 patch.object(api, 'ANTIGRAVITY_CREDENTIALS', root / 'google_accounts.json'):
                result = api.fetch_usage()

            self.assertNotIn('error', result)
            self.assertTrue(result.get('local_estimate'))
            self.assertEqual(result['gemini_5h']['utilization'], 10.0)  # 20 / 200 * 100
            self.assertEqual(result['gemini_weekly']['utilization'], 40.0)  # 20 / 50 * 100
            self.assertEqual(result['session']['steps'], 20)
            self.assertEqual(result['session']['total_steps'], 50)
            self.assertEqual(result['session']['total_conversations'], 2)

    def test_account_without_db_returns_zeroed_window(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            accounts = root / 'google_accounts.json'
            accounts.write_text(json.dumps({'active': 'dev@example.com'}), encoding='utf-8')

            with patch.object(api, 'ANTIGRAVITY_CONFIG_DIR', root), \
                 patch.object(api, 'ANTIGRAVITY_CREDENTIALS', accounts):
                result = api.fetch_usage()

            self.assertNotIn('error', result)
            self.assertTrue(result.get('local_estimate'))
            self.assertEqual(result['five_hour']['utilization'], 0.0)
            self.assertEqual(result['seven_day']['utilization'], 0.0)


if __name__ == '__main__':
    unittest.main()
