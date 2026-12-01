"""
Local Usage Reader for Antigravity
==================================

Strictly local, read-only reader for Google Antigravity activity and account
metadata.

To comply with the Google Antigravity Additional Terms of Service, this module:
- Makes NO outbound HTTP requests to Google Cloud Code or OAuth endpoints.
- Never reads, refreshes, modifies, or transmits Google OAuth tokens.
- Never inspects or probes running Antigravity Language Server processes.

Instead, it reads local Antigravity CLI SQLite conversation history and
``google_accounts.json`` in read-only mode to estimate local activity.
"""
from __future__ import annotations

import datetime
import json
import logging
import re
import sqlite3
from pathlib import Path
from typing import Any

from .i18n import T
from .instance_id import effective_config_dir

log = logging.getLogger(__name__)

__all__ = [
    'API_URL_USAGE', 'API_URL_PROFILE', 'API_URL_PREPAID_CREDITS',
    'ANTIGRAVITY_CONFIG_DIR', 'ANTIGRAVITY_CREDENTIALS',
    'CLAUDE_CONFIG_DIR', 'CLAUDE_CREDENTIALS',
    'read_access_token', 'refresh_google_oauth_token', 'api_headers',
    'fetch_usage', 'fetch_profile', 'fetch_prepaid_credits',
]

# Local config paths (read-only)
ANTIGRAVITY_CONFIG_DIR = effective_config_dir()
ANTIGRAVITY_CREDENTIALS = ANTIGRAVITY_CONFIG_DIR / 'google_accounts.json'

# Aliases for backward-compatibility with callers
CLAUDE_CONFIG_DIR = ANTIGRAVITY_CONFIG_DIR
CLAUDE_CREDENTIALS = ANTIGRAVITY_CREDENTIALS

# Network endpoints intentionally disabled (local-only mode for ToS compliance)
API_URL_USAGE = ''
API_URL_PROFILE = ''
API_URL_PREPAID_CREDITS = ''


def _summary_db_path() -> Path:
    """Return the path to the local Antigravity CLI conversation summaries DB."""
    return ANTIGRAVITY_CONFIG_DIR / 'antigravity-cli' / 'conversation_summaries.db'


def _conversations_dir_path() -> Path:
    """Return the path to the local Antigravity CLI conversations directory."""
    return ANTIGRAVITY_CONFIG_DIR / 'antigravity-cli' / 'conversations'


def _read_local_account_email() -> str | None:
    """Read the active account email from local google_accounts.json (read-only)."""
    accounts_file = ANTIGRAVITY_CREDENTIALS
    if not accounts_file.is_file():
        return None
    try:
        content = accounts_file.read_text(encoding='utf-8').strip()
        if not content:
            return None
        data = json.loads(content)
        if not isinstance(data, dict):
            return None
        active = data.get('active')
        return active.strip() if isinstance(active, str) and active.strip() else None
    except Exception as exc:
        log.debug('Could not read local accounts file: %s', exc)
        return None


def refresh_google_oauth_token() -> bool:
    """Disabled in local-only mode to comply with Google Antigravity ToS."""
    log.debug('OAuth token refresh is disabled in local-only mode')
    return False


def read_access_token() -> str | None:
    """Return a local session identifier without reading or transmitting OAuth tokens.

    Used by the poll loop and cache to detect whether Antigravity is configured
    locally and whether the active account in ``google_accounts.json`` changed.
    """
    email = _read_local_account_email()
    if email:
        return f'local-account:{email}'

    if _summary_db_path().is_file():
        return 'local-sqlite'

    return None


def api_headers() -> dict[str, str]:
    """Return a non-empty local session marker when local Antigravity data exists.

    No OAuth bearer tokens are read or placed into headers.
    """
    if not read_access_token():
        return {}
    return {'X-Local-Mode': '1'}


def fetch_profile() -> dict[str, Any] | None:
    """Build local profile metadata from google_accounts.json without network calls."""
    email = _read_local_account_email()
    has_db = _summary_db_path().is_file()
    if not email and not has_db:
        return None

    display_email = email or 'Local Antigravity User'
    plan = 'Local Telemetry'
    return {
        'email': display_email,
        'display_name': display_email,
        'name': display_email,
        'account': {
            'email': display_email,
            'uuid': email,
        },
        'organization': {
            'name': 'Google Antigravity (Local)',
            'organization_type': plan,
            'uuid': None,
        },
        'tier': plan,
    }


def fetch_prepaid_credits(org_uuid: Any) -> dict[str, Any] | None:
    """Antigravity does not use Anthropic prepaid credits."""
    return None


def _extract_server_message(data: Any) -> str | None:
    return None


def _merge_scoped_limits(data: dict[str, Any]) -> dict[str, Any]:
    return data


def _model_slug(name: str) -> str:
    return re.sub(r'[^a-zA-Z0-9]+', '_', name).strip('_').lower()


def _normalize_prepaid_credits(data: Any) -> dict[str, Any] | None:
    return None


def _parse_retry_after(response: Any) -> int | None:
    return None


def _open_sqlite_readonly(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite database strictly in read-only mode."""
    uri = f'{db_path.resolve().as_uri()}?mode=ro'
    return sqlite3.connect(uri, uri=True, timeout=2)


def _fetch_local_sqlite_telemetry() -> dict[str, Any] | None:
    """Estimate local session and activity statistics from local SQLite history."""
    summary_db = _summary_db_path()
    if not summary_db.is_file():
        return None

    conn: sqlite3.Connection | None = None
    try:
        conn = _open_sqlite_readonly(summary_db)
        c = conn.cursor()
        c.execute('SELECT COUNT(*), SUM(step_count) FROM conversation_summaries')
        row = c.fetchone() or (0, 0)
        total_convs = row[0] or 0
        total_steps = row[1] or 0

        # Today's steps
        today_iso = datetime.date.today().isoformat()
        c.execute(
            'SELECT SUM(step_count) FROM conversation_summaries WHERE last_modified_time >= ?',
            (today_iso,),
        )
        today_steps = (c.fetchone() or (0,))[0] or 0

        # Recent model check
        recent_model = 'gemini-flash'
        convs_dir = _conversations_dir_path()
        if convs_dir.is_dir():
            db_files = sorted(convs_dir.glob('*.db'), key=lambda p: p.stat().st_mtime, reverse=True)
            if db_files:
                c2: sqlite3.Connection | None = None
                try:
                    c2 = _open_sqlite_readonly(db_files[0])
                    cur2 = c2.cursor()
                    cur2.execute('SELECT data FROM gen_metadata ORDER BY idx DESC LIMIT 3')
                    for meta_row in cur2.fetchall():
                        if not meta_row or not meta_row[0]:
                            continue
                        raw = meta_row[0] if isinstance(meta_row[0], bytes) else str(meta_row[0]).encode('utf-8')
                        m = re.findall(rb'gemini-[a-zA-Z0-9.-]+|claude-[a-zA-Z0-9.-]+', raw)
                        if m:
                            recent_model = m[0].decode('utf-8')
                            break
                except Exception:
                    pass
                finally:
                    if c2 is not None:
                        c2.close()

        # Rolling window estimates (local-only activity, not server quota)
        now = datetime.datetime.now(datetime.timezone.utc)
        reset_time = (now + datetime.timedelta(hours=5)).isoformat()
        weekly_reset = (now + datetime.timedelta(days=7)).isoformat()

        flash_pct = min(100.0, round((today_steps / 200.0) * 100.0, 1))
        pro_pct = min(100.0, round((today_steps / 50.0) * 100.0, 1))

        return {
            'local_estimate': True,
            'gemini_5h': {
                'utilization': flash_pct,
                'remaining': round(100.0 - flash_pct, 1),
                'resets_at': reset_time,
                'model_id': recent_model,
            },
            'gemini_weekly': {
                'utilization': pro_pct,
                'remaining': round(100.0 - pro_pct, 1),
                'resets_at': weekly_reset,
                'model_id': recent_model,
            },
            'claude_5h': {
                'utilization': 0.0,
                'remaining': 100.0,
                'resets_at': reset_time,
            },
            'claude_weekly': {
                'utilization': 0.0,
                'remaining': 100.0,
                'resets_at': weekly_reset,
            },
            'gemini_flash': {
                'utilization': flash_pct,
                'resets_at': reset_time,
            },
            'gemini_pro': {
                'utilization': pro_pct,
                'resets_at': weekly_reset,
            },
            'five_hour': {
                'utilization': flash_pct,
                'resets_at': reset_time,
            },
            'seven_day': {
                'utilization': pro_pct,
                'resets_at': weekly_reset,
            },
            'session': {
                'utilization': flash_pct,
                'resets_at': reset_time,
                'steps': today_steps,
                'total_steps': total_steps,
                'total_conversations': total_convs,
            },
        }
    except Exception as exc:
        log.debug('Local SQLite telemetry reading failed: %s', exc)
        return None
    finally:
        if conn is not None:
            conn.close()


def fetch_usage() -> dict[str, Any]:
    """Fetch local-only activity estimates for Antigravity.

    Resolution order (100% offline, zero OAuth/cloud/RPC access):
    1. Local SQLite conversation telemetry (read-only).
    2. Default zeroed window when an account exists locally with no history yet.
    """
    session = read_access_token()
    if not session:
        return {'error': T.get('no_token', 'No local Antigravity data found. Sign in via agy.')}

    local_usage = _fetch_local_sqlite_telemetry()
    if local_usage:
        return local_usage

    now = datetime.datetime.now(datetime.timezone.utc)
    reset_5h = (now + datetime.timedelta(hours=5)).isoformat()
    reset_7d = (now + datetime.timedelta(days=7)).isoformat()
    return {
        'local_estimate': True,
        'gemini_5h': {
            'utilization': 0.0,
            'remaining': 100.0,
            'resets_at': reset_5h,
        },
        'gemini_flash': {
            'utilization': 0.0,
            'remaining': 100.0,
            'resets_at': reset_5h,
        },
        'gemini_weekly': {
            'utilization': 0.0,
            'remaining': 100.0,
            'resets_at': reset_7d,
        },
        'gemini_pro': {
            'utilization': 0.0,
            'remaining': 100.0,
            'resets_at': reset_7d,
        },
        'claude_5h': {
            'utilization': 0.0,
            'remaining': 100.0,
            'resets_at': reset_5h,
        },
        'claude_session': {
            'utilization': 0.0,
            'remaining': 100.0,
            'resets_at': reset_5h,
        },
        'claude_weekly': {
            'utilization': 0.0,
            'remaining': 100.0,
            'resets_at': reset_7d,
        },
        'five_hour': {
            'utilization': 0.0,
            'resets_at': reset_5h,
        },
        'seven_day': {
            'utilization': 0.0,
            'resets_at': reset_7d,
        },
        'session': {
            'utilization': 0.0,
            'resets_at': reset_5h,
            'steps': 0,
        },
    }
