# Usage Monitor for Antigravity v0.1.2 🛡️

> [!CAUTION]
> ### Important Notice: Google Antigravity Terms of Service Compliance Update
>
> Google updated the **Google Antigravity Additional Terms of Service** to explicitly prohibit third-party tools from accessing Antigravity services or reusing Antigravity OAuth credentials.
>
> - **Upgrade immediately if you used `v0.1.1` or earlier:** Older builds directly queried Google's internal Cloud Code endpoints (`cloudcode-pa.googleapis.com`), refreshed OAuth tokens from `oauth_creds.json`, and probed the local Language Server RPC. Continuing to use `v0.1.1` or earlier carries a risk of **Antigravity / Gemini CLI account suspension**.
> - **Accuracy limitation in `v0.1.2`:** Because Google does not provide an official public API or local quota cache, `v0.1.2` operates **100% offline** and only displays **rough local activity estimates** derived from local CLI SQLite history — **not** your official server-side quota. For exact quotas, check the built-in Antigravity IDE dashboard or Antigravity CLI indicators.

---

## 📋 What Changed in v0.1.2

### 🔒 Removed All High-Risk Network, OAuth, and Process-Probing Code
- **Removed Cloud Code API calls:** Deleted all outbound HTTP requests to `cloudcode-pa.googleapis.com/v1internal:retrieveUserQuotaSummary` and `v1internal:loadCodeAssist`, as well as spoofed `User-Agent: Antigravity/1.4.3` headers.
- **Removed Google OAuth token access & refresh:** Stopped reading/modifying `oauth_creds.json` and `antigravity-acp/acp_token.json`, and disabled direct OAuth refresh requests to `https://oauth2.googleapis.com/token`.
- **Removed Language Server process probing:** Deleted Windows `ReadProcessMemory` / `NtQueryInformationProcess` command-line inspection, `--csrf_token` extraction, and localhost Connect-RPC polling (`127.0.0.1`).

### 💻 Local-Only, Read-Only Mode
- Reads `~/.gemini/antigravity-cli/conversation_summaries.db` and `conversations/*.db` strictly in **SQLite read-only mode** (`?mode=ro`) to estimate local CLI activity.
- Reads `~/.gemini/google_accounts.json` locally (read-only) for active account display and account-switch detection.
- Zero outbound HTTP requests; zero OAuth credential access.

### 📝 Documentation & Tests
- Added prominent Google Antigravity ToS disclaimers to `README.md`, `PRIVACY.md`, and `RELEASE_NOTES.md`.
- Replaced legacy upstream API tests in `tests/test_api.py` with local-only compliance and read-only SQLite unit tests.
- Bumped package and Windows PE version metadata to `0.1.2`.

---

## 💾 Downloads & Installation

- **Windows**: Download **`UsageMonitorForAntigravity.exe`** from the **Assets** section below. Portable single-executable, zero setup required.
- **Source / Linux**: Clone repository and run `python -m usage_monitor_for_antigravity`.
