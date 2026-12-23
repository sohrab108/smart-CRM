# Integrations

## Website chat

Enable Website chat in Settings and share the resulting link. The visitor page uses the same origin as Smart CRM. A private per-visitor capability lives in browser session storage. Browser reloads retain the conversation within that tab.

## AI drafts (OpenAI or Gemini)

Set `AI_PROVIDER=openai` (default), `OPENAI_API_KEY` and `OPENAI_MODEL` on the API host, or `AI_PROVIDER=gemini`, `GEMINI_API_KEY` and `GEMINI_MODEL` (local tested model: `gemini-3.1-flash-lite`). OpenAI uses Chat Completions JSON with `store=false`; Gemini uses native generateContent structured JSON. Optional `GEMINI_HTTPS_PROXY` selects a configured HTTP proxy. Enable AI drafts in workspace Settings and request a draft from an open conversation. Both providers receive recent conversation text and tenant-scoped evidence; configure provider privacy and data-processing terms before real customer use. Use synthetic data on free tiers. An operator must review and explicitly send the draft. [Gemini structured outputs](https://ai.google.dev/gemini-api/docs/structured-output)

## Telegram

Create a dedicated bot with BotFather. The workspace owner or administrator opens Integrations, pastes its token into the masked input, and selects Connect. An eye button can reveal the input before submission. The API validates the bot, displays its username, and stores the token plus a generated webhook secret encrypted with AES-256 under tenant RLS. Stored secrets are never returned by status endpoints. A bot can belong to only one workspace. Disconnect the current bot before selecting a different bot. Reconnect uses the saved credentials.

Set an independent 64-character hexadecimal `TELEGRAM_TOKEN_KEY` on both API and worker before enabling panel token setup. The Windows launcher and native development setup generate it once in the private environment file; Docker setup documents generation. Preserve and securely back up that key separately from database backups; losing it requires reconnecting each bot. Existing `TELEGRAM_BOTS_JSON` deployment mappings continue as a fallback for workspaces without panel credentials. Do not configure a duplicate bot in deployment secrets. No process restart is needed for subsequent panel connections.

Connection setup calls getMe and checks getWebhookInfo before recording a connection. HTTPS deployments configure an authenticated webhook. Loopback HTTP deployments use worker polling instead; they require a dedicated bot without a webhook and only one running worker for that bot. Only private text messages are processed. The worker records Telegram acceptance as sent. Delivery to the recipient is unavailable. An ambiguous transfer becomes unknown and requires human review before a fresh reply. Explicit Telegram retry intervals can reschedule a queued message. [Telegram Bot API](https://core.telegram.org/bots/api)

If the local network requires an HTTP CONNECT proxy, set TELEGRAM_HTTPS_PROXY on both processes. Telegram requests use this explicit proxy only; the application does not modify system proxy settings.

## Account email

Set SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM, and an independent APP_ACCOUNT_SECRET on the API and worker. The worker uses authenticated implicit TLS. Set REQUIRE_EMAIL_VERIFICATION=1 for hosted use. Test delivery, mailbox authentication, and the verification and reset links before opening sign-up.

## Remaining provider work

See FEATURE_MATRIX.md for Shopify, WooCommerce, WhatsApp, Instagram, inbound support email, and billing coverage.
