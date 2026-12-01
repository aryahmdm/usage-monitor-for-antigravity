# Privacy Policy

**Usage Monitor for Antigravity** is a local desktop application that monitors your Google Antigravity (`agy`) quota and rate limits.
It runs on Windows and Linux.

> [!NOTE]
> **Attribution**: This project is adapted and forked from the original [Usage Monitor for Claude](https://github.com/jens-duttke/usage-monitor-for-claude) by [Jens Duttke](https://github.com/jens-duttke).

## Data Collection

This application does **not** collect, store, or transmit any personal data.

## Communication & Activity Retrieval

This application operates **100% locally and offline** to comply with the Google Antigravity Additional Terms of Service:

- It makes **no outbound network requests** to Google Cloud Code, OAuth endpoints, or any third-party servers.
- It reads local Antigravity CLI SQLite conversation history (`~/.gemini/antigravity-cli/conversation_summaries.db` and `conversations/*.db`) in **read-only mode** to estimate local activity.
- It does not probe or inspect running Antigravity Language Server processes.

## Credentials

The application **never reads, refreshes, modifies, logs, copies, or transmits** your Google OAuth access tokens or refresh tokens (`oauth_creds.json`). It only reads the active account email from `~/.gemini/google_accounts.json` locally for display and account-switch detection.

## Local Storage

All usage data is kept in memory only and discarded when the application closes. An optional settings file (`usage-monitor-settings.json`) is read-only. The complete list of what the application changes on your system follows - there is nothing else.

**On Windows** no files are written at all. Two values are written to the registry, both under `HKEY_CURRENT_USER`:

- `Software\Classes\AppUserModelId\Antigravity.UsageMonitor` - the display name and icon shown in the header of the application's notifications. Re-registered on every start.
- `Software\Microsoft\Windows\CurrentVersion\Run` - the autostart entry (`UsageMonitorForAntigravity`). Written only when you enable autostart from the tray menu, removed when you disable it again.

**On Linux** the registry has no equivalent, so the same two concerns need files:

- `~/.config/autostart/usage-monitor-for-antigravity.desktop` - the autostart entry. Written only when you enable autostart from the tray menu, removed when you disable it again.
- `$XDG_RUNTIME_DIR/usage-monitor-for-antigravity.lock` - a lock file that prevents a second instance from running. It holds the process id and version, is created with owner-only permissions (`0600`), and lives in the session's runtime directory, which the system clears at logout.

Monitoring a secondary account (`--config-dir`) adds a suffix to those names, so each account gets its own entry.

## Third-Party Services

The application does not integrate with any analytics, tracking, advertising, or telemetry services.
