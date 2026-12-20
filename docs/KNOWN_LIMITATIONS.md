# Known limitations

- The verified local runtime is FastAPI, PostgreSQL and a vanilla browser client. Next.js, Redis, S3, pgvector, and distributed infrastructure were deferred. Ingestion supports text-based PDFs, the first XLSX sheet, and bounded file sizes.
- AI uses a lexical evidence pipeline with OpenAI and Gemini draft adapters. Live inference requires a valid configured model and key. Gemini has been tested with synthetic policy and handoff scenarios; customer messages still require review before sending. SMTP and Telegram also require live credentials and infrastructure.
- Website chat is a hosted support link. Inbox updates use polling. Telegram text replies distinguish provider acceptance from unknown or failed submissions.
- Several platform areas remain unimplemented, including commerce sync, WhatsApp, Instagram, campaigns, loyalty, predictive pipelines, controlled natural-language analytics, advanced AI agents, and subscription billing.
- Production traffic, restore testing on an independent host, penetration testing, fuller accessibility and localization, external system retention, and external provider onboarding still require work.
- The feature matrix details partial implementations and the exact remaining scope.
