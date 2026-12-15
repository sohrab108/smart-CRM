# Integrations

## Website chat

Enable Website chat in Settings and share the resulting link. The visitor page uses the same origin as Smart CRM. A private per-visitor capability lives in browser session storage. Browser reloads retain the conversation within that tab.

## OpenAI drafts

Set OPENAI_API_KEY and OPENAI_MODEL on the API host. Use a model supporting Chat Completions JSON output. In the workspace, enable AI drafts in Settings and request a draft from an open conversation. The provider receives recent conversation text and tenant-scoped evidence when an operator requests a draft. Configure provider privacy and data-processing terms before enabling it. Smart CRM uses the provider's store=false flag and requires an operator to review and send the reply. Live inference needs a valid key and model. [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)

## Telegram

Create a dedicated bot and a distinct high-entropy URL-safe webhook secret per workspace. Set TELEGRAM_BOTS_JSON on both the API and worker. The mapping keys are workspace UUIDs, and each value has token and secret fields. Keep the mapping in deployment secrets. The same bot and webhook secret cannot serve multiple workspaces. Recreate the processes after changing secrets, then select Verify connection on the workspace Integrations screen.

Connection setup calls getMe, configures an authenticated HTTPS webhook, and checks getWebhookInfo before recording a connection. Only private text messages are processed. The worker records Telegram acceptance as sent. Delivery to the recipient is unavailable. An ambiguous transfer becomes unknown and requires human review before a fresh reply. Explicit Telegram retry intervals can reschedule a queued message. [Telegram Bot API](https://core.telegram.org/bots/api)

## Account email

Set SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM, and an independent APP_ACCOUNT_SECRET on the API and worker. The worker uses authenticated implicit TLS. Set REQUIRE_EMAIL_VERIFICATION=1 for hosted use. Test delivery, mailbox authentication, and the verification and reset links before opening sign-up.

## Remaining provider work

See FEATURE_MATRIX.md for Shopify, WooCommerce, WhatsApp, Instagram, inbound support email, and billing coverage.
