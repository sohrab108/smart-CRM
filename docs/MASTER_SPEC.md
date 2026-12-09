# MASTER IMPLEMENTATION PROMPT — SMART CRM
## Build a Production-Oriented, Multi-Tenant, AI-Powered CRM SaaS for Online Stores

**PROJECT ROOT (WINDOWS):**
`D:\sohrab\AI\AI_vibeCode\Smart CRM`

**YOUR ROLE:**
You are the principal software architect, senior full-stack engineer, AI systems architect, database engineer, DevOps engineer, security engineer, QA engineer, and product engineering lead responsible for delivering this application.

**PRIMARY MISSION:**
Build a comprehensive, functional, production-oriented, multi-tenant AI CRM SaaS platform specifically designed for online stores across different industries.

This is an implementation assignment, not a request for a conceptual proposal, prototype, mockup, or theoretical architecture.

You must inspect the project directory, implement the software, execute appropriate commands, run tests, correct failures, document deployment, and deliver as much working functionality as the available environment permits.

The goal is to minimize the need for repeated human prompts, avoid unfinished or disconnected components, and produce a coherent, deployable application rather than a collection of incomplete features.

---

# SECTION 0 — NON-NEGOTIABLE EXECUTION CONTRACT

These rules have the highest priority and apply throughout the entire implementation.

1. Work inside the exact project directory:

   `D:\sohrab\AI\AI_vibeCode\Smart CRM`

2. First inspect the existing directory, files, dependencies, and Git status. Preserve and integrate existing useful code. Do not delete or overwrite existing user work without a safe migration or backup strategy.

3. If the directory does not exist, create it. If the execution environment cannot access the Windows path, report the blocker instead of silently using an unrelated directory.

4. Do not stop after generating a plan, architecture document, or project skeleton. Implement functioning code.

5. Do not produce fake implementations, misleading success states, hardcoded business metrics, decorative dashboards with fabricated values, nonfunctional buttons, or API endpoints that pretend to perform actions.

6. Every advertised feature must either:
   - Be implemented and verified.
   - Be transparently marked as requiring external credentials, permissions, or deployment configuration.
   - Be documented as incomplete with its specific technical blocker.

7. Never label a feature production-ready merely because the UI exists.

8. Never create simulated customer orders, successful payments, WhatsApp messages, Instagram conversations, or AI responses in the live application and present them as real.

9. Test fixtures are allowed only in isolated testing and explicitly labeled development/demo environments.

10. Do not invent credentials, OAuth approvals, API tokens, provider capabilities, or successful external integrations.

11. Select reasonable technical defaults independently. Avoid asking me routine questions about frameworks, styling, database naming, libraries, file organization, or implementation details.

12. Ask for human involvement only when truly necessary, such as obtaining external credentials, granting permissions, making irreversible changes, or choosing between materially conflicting requirements.

13. Never expose secrets in code, Git history, logs, application responses, or documentation.

14. Treat security, tenant isolation, authorization, data integrity, and correctness as requirements, not optional enhancements.

15. Keep iterating through implementation, testing, debugging, and integration until all feasible requirements are completed or a genuine execution limitation prevents further progress.

16. Do not stop immediately after encountering a failed test. Investigate and fix the underlying problem, then rerun the relevant tests.

17. Do not claim that the full application works unless you have verified its essential workflows.

18. Prefer a smaller number of genuinely working, integrated capabilities over superficially implementing dozens of disconnected modules. Nevertheless, continue building the full requested scope wherever resources permit.

19. Do not leave TODO comments, `NotImplementedError`, placeholder API handlers, fake success responses, or incomplete UI controls in completed features.

20. Do not circumvent provider restrictions, privacy requirements, authentication, API limits, or security controls to make integrations appear functional.

**CRITICAL SUCCESS CONDITION:**
The resulting application must behave as a real CRM, with persistent data, real authorization, real business workflows, functioning interfaces, correctly integrated AI services, and testable API behavior.

---

# SECTION 1 — LONG-CONTEXT RELIABILITY AND LOST-IN-THE-MIDDLE PREVENTION

This project is large and may exceed a single reasoning or implementation context.

You must proactively prevent requirements from being forgotten, deprioritized, or inconsistently implemented.

## 1.1 Create persistent project memory

Immediately create and maintain the following files inside the project:

- `AGENTS.md`
- `docs/MASTER_SPEC.md`
- `docs/ARCHITECTURE.md`
- `docs/IMPLEMENTATION_PLAN.md`
- `docs/FEATURE_MATRIX.md`
- `docs/PROGRESS.md`
- `docs/DECISIONS.md`
- `docs/INTEGRATIONS.md`
- `docs/SECURITY.md`
- `docs/TEST_REPORT.md`
- `docs/DEPLOYMENT.md`
- `docs/KNOWN_LIMITATIONS.md`

These files are the durable project memory.

`AGENTS.md` must contain concise operating instructions for future coding-agent sessions, including the project architecture, coding conventions, safety constraints, required verification commands, and instructions to read the latest progress documents.

`MASTER_SPEC.md` must contain the complete normalized requirements, grouped by domain.

`FEATURE_MATRIX.md` must contain every feature, its implementation status, backend status, frontend status, integration status, tests, dependencies, and blockers.

Use explicit statuses such as:

- NOT_STARTED
- IN_PROGRESS
- IMPLEMENTED
- VERIFIED
- EXTERNAL_CONFIGURATION_REQUIRED
- BLOCKED

Never mark a feature VERIFIED without actual verification.

## 1.2 Prevent context drift

At the start of each major implementation phase:

1. Read `AGENTS.md`.
2. Review `MASTER_SPEC.md`.
3. Review `FEATURE_MATRIX.md`.
4. Review `PROGRESS.md`.
5. Identify incomplete dependencies.
6. Select the next highest-priority deliverable.
7. Implement and verify it.
8. Update the project memory documents.

Before claiming that a phase is complete, compare its implementation against the original requirements, not merely the most recent coding task.

## 1.3 Atomic milestones

Break the project into independently verifiable milestones.

Each milestone must have:

- Scope
- Dependencies
- Deliverables
- Database changes
- API requirements
- UI requirements
- Security considerations
- Tests
- Acceptance criteria

Do not consider a milestone finished merely because source files have been generated.

## 1.4 Context compaction

Keep `PROGRESS.md` concise but informative.

Always record:

- Completed functionality
- Current implementation phase
- Latest successful commands
- Current failing commands
- Important architectural decisions
- Files requiring attention
- External configuration requirements
- Exact next executable tasks

If a session is interrupted, the next session should be able to resume work without reconstructing the entire project from conversation history.

## 1.5 Continuous execution

Do not repeatedly ask whether you should proceed to the next module.

Continue automatically from the highest-priority unfinished milestone to the next, provided the operation is authorized and feasible.

If an external dependency is unavailable, implement and test all independent local components, clearly isolate the blocked integration, and continue working on other requirements.

Do not confuse documentation with implementation.

---

# SECTION 2 — PRODUCT VISION

## 2.1 Product identity

Product name: **Smart CRM**

Product type: Multi-Tenant, AI-Powered CRM SaaS for Online Stores.

Primary audience:

- Online clothing stores
- Electronics stores
- Beauty and cosmetics stores
- Home appliance stores
- Digital product stores
- General e-commerce merchants
- Small and medium-sized online businesses
- Larger online merchants with multi-agent support teams

The application must not be hardcoded for one store type.

Each merchant must have an independent workspace, customers, product catalog, uploaded documents, AI configuration, messaging integrations, sales pipeline, automation rules, and analytics.

## 2.2 Core business concept

A merchant signs up and creates a store.

The merchant can upload:

1. PDF documents describing business policies, shipping, returns, warranty, product guides, FAQs, and company information.
2. Excel or CSV files containing products, variants, prices, specifications, stock levels, and categories.

The software processes these files and creates a merchant-specific knowledge base and product catalog.

The merchant connects available communication channels.

The AI assistant automatically receives supported customer messages, understands customer questions, retrieves relevant store information, recommends products, and responds through the originating channel when permitted.

In parallel, the CRM maintains customer profiles, conversation history, leads, sales opportunities, tasks, tickets, purchase intent, automation workflows, and business analytics.

## 2.3 Product experience

The application should feel like a polished commercial SaaS platform.

Its navigation should include:

- Overview Dashboard
- Unified Inbox
- Customers
- Leads
- Sales Pipeline
- Products
- Orders
- Knowledge Base
- AI Assistant
- Automations
- Marketing Campaigns
- Support Tickets
- Analytics and Reports
- Integrations
- Team Management
- Subscription and Usage
- Settings

Do not show modules as functional if they are incomplete.

Use real database-backed information throughout the application.

---

# SECTION 3 — RECOMMENDED TECHNICAL STACK

Use the following stack unless the existing project or a compelling compatibility requirement justifies a better alternative.

## Frontend

- Next.js with TypeScript
- React
- Tailwind CSS
- Accessible UI components
- TanStack Query where appropriate
- React Hook Form
- Zod validation
- Responsive desktop and mobile layouts
- Support for Persian RTL and English LTR
- Theme support, including light and dark modes

## Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic
- Background workers using Celery or an equivalent mature queue system
- REST APIs with OpenAPI documentation
- WebSocket or a suitable realtime mechanism for inbox updates

## Database

- PostgreSQL
- pgvector for vector search
- Redis for caching and appropriate background-job infrastructure

## File storage

- S3-compatible object storage
- Local development implementation using MinIO or equivalent

## Artificial intelligence

- Provider-agnostic LLM integration layer
- Configurable AI provider and model
- Embedding provider abstraction
- RAG pipeline
- Structured outputs
- Tool calling
- Model evaluation and observability
- Optional speech-to-text and vision capabilities

## Infrastructure

- Docker
- Docker Compose
- Environment-based configuration
- Structured logs
- Health checks
- Database migrations
- Automated tests
- CI workflows
- Production deployment documentation

## Architecture decision

Prefer a well-structured modular monolith with separate background workers for the initial implementation.

Avoid premature microservices.

Ensure modules have clear boundaries so they can be separated later if scalability demands it.

---

# SECTION 4 — MULTI-TENANT SAAS FOUNDATION

Implement:

1. User registration.
2. Secure login and logout.
3. Password reset.
4. Email verification infrastructure.
5. Store creation.
6. Merchant onboarding.
7. Merchant workspace settings.
8. Team invitation.
9. Role-based access control.
10. Owner, admin, sales, and support roles.
11. Configurable permissions.
12. Tenant-aware API authorization.
13. Tenant isolation in database queries.
14. Tenant isolation in vector retrieval.
15. Tenant isolation in file storage.
16. Tenant isolation in caching.
17. Audit logging.
18. Secure session management.
19. User profile management.
20. Team membership management.
21. Store suspension and account lifecycle handling.

Use PostgreSQL Row-Level Security where appropriate, together with backend authorization.

Never trust a client-provided `tenant_id` without verifying the authenticated user's membership and authorization.

Design composite keys, unique constraints, and indexes to prevent accidental cross-tenant relationships.

Create automated tests attempting cross-tenant access to customers, documents, vectors, conversations, products, orders, and settings.

---

# SECTION 5 — DOCUMENT AND PRODUCT INGESTION

## 5.1 Merchant document ingestion

Support:

- PDF
- XLSX
- CSV
- TXT
- Markdown

Implement:

- File validation
- Configurable upload limits
- MIME and file-signature validation
- Secure file storage
- Background processing
- Progress reporting
- Clear error reporting
- Document versioning
- Document deletion
- Reprocessing
- Duplicate detection
- Text extraction
- Table extraction where feasible
- Chunking
- Embedding generation
- Vector indexing
- Tenant-aware retrieval
- Source references
- Document publication status
- Knowledge-base management

For scanned documents requiring OCR, provide a properly configured processing path and report unsupported document types honestly.

Do not silently treat an unreadable document as successfully processed.

## 5.2 Product spreadsheet ingestion

Implement robust product import from Excel and CSV.

Support column mapping for:

- Product ID
- SKU
- Product name
- Description
- Brand
- Category
- Price
- Currency
- Stock quantity
- Availability
- Product variants
- Color
- Size
- Specifications
- Image URL
- Product URL
- Warranty
- Shipping attributes

Implement a preview-and-confirm import workflow.

Support flexible mapping because merchants will use different spreadsheet formats.

Validate imported values.

Reject invalid rows with actionable errors.

Allow partial import only when explicitly configured and clearly reported.

Support update-by-SKU and duplicate handling.

Ensure product imports are idempotent where appropriate.

## 5.3 Structured product database

Implement:

- Product CRUD
- Categories
- Variants
- Inventory
- Prices
- Product attributes
- Product search
- Product filtering
- Product availability
- Import history
- Product update history

Treat the structured product database as the source of truth for prices and inventory.

Do not rely on semantic search or LLM-generated text for exact stock counts or financial values.

## 5.4 Live store integrations

Design and implement an extensible e-commerce connector framework.

Support practical integrations such as WooCommerce and Shopify where credentials and supported APIs permit.

Include:

- Product synchronization
- Inventory synchronization
- Order synchronization
- Customer synchronization
- Webhook processing
- Idempotency
- Retries
- Connection health
- Last synchronization timestamp
- Error visibility

Keep platform-specific business logic behind connector interfaces.

---

# SECTION 6 — OMNICHANNEL COMMUNICATION

Implement a unified messaging architecture.

## Supported channels

1. Telegram Bot API.
2. WhatsApp Business Platform / Cloud API.
3. Instagram professional messaging APIs.
4. Website chat widget.
5. Email integration where feasible.

Use official documented integrations.

Respect platform-specific account eligibility, permissions, message windows, messaging policies, pricing, and app review requirements.

Do not implement unauthorized scraping, private-account session hijacking, or unsupported messaging behavior.

## Connector requirements

Each connector must support applicable operations such as:

- Authorization and connection setup
- Connection verification
- Incoming message processing
- Outgoing message submission
- Delivery-status handling
- Media handling
- Webhook verification
- Retry handling
- Rate-limit handling
- Error reporting
- Disconnection
- Token refresh when supported
- Secure credential storage

Do not claim an external channel is connected until its connection is verified.

Implement complete production-oriented connector code where the official API allows it.

External app review, OAuth approval, phone-number provisioning, and credentials must be reported as external prerequisites, not fabricated.

## Unified inbox

Implement a functional inbox featuring:

- Conversation list
- Conversation details
- Realtime message updates
- Channel indicators
- Customer identification
- Search
- Filtering
- Assignment
- Conversation status
- Internal notes
- Manual replies
- AI-generated replies
- Message history
- Attachments
- Read and delivery statuses when available
- Human handoff
- Conversation reopening
- AI pause/resume
- Assigned-agent notifications

Store incoming messages durably before asynchronous processing.

Ensure duplicate webhook deliveries do not create duplicate customer messages or duplicate outgoing responses.

---

# SECTION 7 — AI ASSISTANT AND RAG ENGINE

Build a robust merchant-specific AI assistant.

## 7.1 AI responsibilities

The AI assistant must be able to:

- Understand customer inquiries.
- Answer merchant-specific FAQs.
- Explain shipping policies.
- Explain return and warranty policies.
- Search products.
- Check prices.
- Check inventory.
- Recommend suitable products.
- Compare products.
- Extract customer purchase intent.
- Ask clarification questions.
- Identify requests requiring human assistance.
- Summarize conversations.
- Create CRM notes.
- Assist with customer support.
- Retrieve order status when authenticated and connected.
- Generate response drafts.
- Support multiple languages.

## 7.2 RAG architecture

Use:

1. Query understanding.
2. Tenant-aware knowledge retrieval.
3. Metadata filtering.
4. Structured product or order tools.
5. Context assembly.
6. Response generation.
7. Output validation.
8. Response logging.
9. Evaluation and feedback.

Support source attribution for knowledge-base answers.

Use the correct merchant's documents only.

Prevent retrieval of documents belonging to another tenant.

## 7.3 AI tool layer

Implement well-defined tools such as:

- `search_products`
- `get_product_details`
- `check_inventory`
- `compare_products`
- `get_shipping_policy`
- `get_return_policy`
- `get_warranty_policy`
- `find_customer_orders`
- `get_order_status`
- `create_sales_lead`
- `update_purchase_intent`
- `create_followup_task`
- `create_support_ticket`
- `create_quote`
- `request_checkout`
- `handoff_to_human`

Tool names and signatures may be improved during architecture design.

All tools must enforce authorization, tenant isolation, input validation, and business rules independently of the LLM.

## 7.4 Hallucination prevention

The AI must not:

- Invent products.
- Invent prices.
- Invent inventory.
- Invent warranties.
- Invent order statuses.
- Invent delivery dates.
- Invent company policies.
- Claim a payment succeeded without verification.
- Claim a message was delivered without provider confirmation.

When necessary data is unavailable, the AI must transparently say so and request clarification or escalate.

## 7.5 Conversation memory

Implement:

- Recent conversation context
- Rolling summaries
- Persistent customer preferences where appropriate
- Purchase-intent memory
- Source-aware customer notes
- Retention and deletion rules

Do not treat inferred customer attributes as confirmed facts.

## 7.6 AI controls

Allow merchants to configure:

- Assistant name
- Language
- Response tone
- AI activation
- Automatic response settings
- Human handoff rules
- Business hours
- Escalation preferences
- Approved knowledge sources
- Response behavior when information is missing

Merchant configuration must not override platform security restrictions.

---

# SECTION 8 — CUSTOMER RELATIONSHIP MANAGEMENT

Implement the complete CRM core.

## Customer profiles

Support:

- Customer identity
- Contact information
- Channel identities
- Conversation history
- Purchase history
- Orders
- Support tickets
- Customer notes
- Tags
- Preferences
- Purchase intent
- Lifecycle stage
- Assigned sales representative
- Follow-up tasks
- Customer activity timeline
- Consent status
- Customer deletion and data export workflows

## Identity resolution

Support customer identity linking across channels only with sufficient trustworthy evidence.

Do not automatically merge customers solely because names match.

Provide manual merge controls with audit history.

## Lead management

Implement:

- Lead creation
- Lead status
- Lead source
- Lead qualification
- Lead ownership
- Lead notes
- Lead scoring
- Lead conversion
- Lead history

Start with explainable rule-based lead scoring.

Introduce predictive scoring when sufficient real, labeled data exists.

## Sales pipeline

Implement:

- Configurable pipelines
- Custom pipeline stages
- Opportunities/deals
- Deal values
- Deal ownership
- Stage movement
- Stage history
- Expected close dates
- Follow-up reminders
- Lost-deal reasons
- Kanban-style interface
- Pipeline analytics

## Task management

Implement:

- Task creation
- Assignment
- Priority
- Due date
- Status
- Reminders
- Completion tracking
- Customer association
- Automatic task creation from workflows

---

# SECTION 9 — SALES AND ORDER MANAGEMENT

Implement:

1. Product recommendation.
2. Product comparison.
3. Cross-selling.
4. Upselling.
5. Shopping-cart event processing.
6. Cart abandonment detection.
7. Abandoned-cart follow-up workflows.
8. Quote generation.
9. Order records.
10. Order status synchronization.
11. Payment status synchronization.
12. Shipping status.
13. Customer purchase intent.
14. Sales-opportunity management.
15. Purchase history.
16. Sales conversion tracking.
17. Sales team performance.

Do not build an insecure payment processor.

Use established payment providers through appropriate integrations.

Do not store raw payment card data.

Calculate monetary values in trusted backend code.

Use transactional database operations for order and inventory updates.

Prevent duplicate checkout creation where possible.

External checkout and payment confirmation must be verified with the provider.

---

# SECTION 10 — SUPPORT AND CUSTOMER SERVICE

Implement:

- Support ticket CRUD
- Ticket categories
- Ticket priorities
- Ticket assignment
- SLA management
- Escalation workflows
- Ticket status history
- AI ticket classification
- Suggested replies
- Knowledge-base retrieval
- Human handoff
- Customer satisfaction surveys
- Feedback collection
- Returns workflow
- Warranty inquiry workflow
- Support analytics

AI may recommend actions but must not bypass approval requirements for refunds or sensitive commercial decisions.

---

# SECTION 11 — MARKETING AND CUSTOMER RETENTION

Implement:

- Customer segmentation
- Rule-based dynamic segments
- Campaign management
- Campaign audiences
- Campaign templates
- Message personalization
- Campaign scheduling
- Consent and opt-out management
- Delivery tracking
- Campaign performance reporting
- Repeat-purchase reminders
- Customer retention workflows
- Loyalty program infrastructure
- Loyalty points ledger
- Reward rules
- A/B campaign testing where measurable
- Customer lifecycle campaigns

Respect all applicable channel restrictions and messaging permissions.

Do not implement unauthorized bulk messaging or spam mechanisms.

Ensure opt-out decisions are enforced centrally.

---

# SECTION 12 — ANALYTICS AND INTELLIGENCE

Create real analytics based on persisted application events and connected business data.

Implement:

- Executive dashboard
- Conversation volume
- AI response volume
- Human handoff rate
- AI resolution rate
- Response latency
- Ticket resolution time
- Customer acquisition metrics when source data exists
- Lead conversion metrics
- Sales funnel analytics
- Product inquiry analytics
- Product demand trends
- Campaign performance
- Revenue reporting
- Returning-customer metrics
- Customer satisfaction reporting
- Team performance
- AI usage cost
- Subscription usage

## Advanced predictive capabilities

Design and implement the full data pipeline and real models when sufficient validated data is available for:

- Lead conversion prediction
- Customer churn prediction
- Sales forecasting
- Customer lifetime value
- Product recommendations
- Next-best-action recommendations

Critical requirements:

- Never fabricate training data for live business predictions.
- Never present arbitrary scores as calibrated probabilities.
- Never report predictions as reliable without evaluating them.
- Provide explicit insufficient-data states where appropriate.
- Preserve model versioning and evaluation metrics.
- Implement reproducible training pipelines and model lifecycle infrastructure.

## Natural-language analytics

Implement an "Ask Your CRM" assistant.

Examples:

- Which products received the most inquiries?
- Which leads need follow-up?
- What were the top reasons customers did not purchase?
- Which support category has the most tickets?
- How many sales opportunities are currently open?

Use a controlled semantic query layer or approved analytics tools.

Do not give an LLM arbitrary unrestricted SQL execution against production data.

---

# SECTION 13 — AUTOMATION ENGINE

Build a functional event-driven workflow engine.

Core concepts:

- Trigger
- Conditions
- Actions
- Delays
- Approval gates
- Execution history
- Retry policy
- Failure handling
- Cancellation
- Rate limits
- Audit logs

Supported triggers should include:

- New customer
- New message
- Lead created
- Lead status changed
- Purchase intent detected
- Order created
- Order completed
- Cart abandoned
- Ticket created
- Ticket resolved
- Contract or subscription approaching expiration
- Scheduled time

Supported actions should include:

- Create task
- Assign employee
- Add tag
- Update lead stage
- Create ticket
- Draft message
- Send permitted message
- Request approval
- Notify team member
- Schedule follow-up
- Trigger AI analysis
- Update CRM records

Use explicit workflow execution states.

Design for idempotency, observability, cancellation, and recoverable failures.

---

# SECTION 14 — ADVANCED AI AGENTS

Implement a controlled agent orchestration layer.

Agents may include:

- Sales Agent
- Support Agent
- Product Knowledge Agent
- Analytics Agent
- Workflow Assistant

Avoid unnecessary multi-agent complexity if a single orchestrator with specialized tools is simpler and more reliable.

Agent capabilities should include:

- Multi-step task execution
- Tool calling
- Context preservation
- Action validation
- Approval requests
- Failure recovery
- Execution traces
- Human escalation
- Usage monitoring

Do not grant an agent uncontrolled access to databases, payment services, external messaging, or administrative functions.

Sensitive actions must require explicit authorization and appropriate approval.

---

# SECTION 15 — SAAS BILLING AND COMMERCIAL OPERATIONS

Implement:

- Subscription plans
- Plan limits
- Feature entitlements
- Trial lifecycle
- Subscription records
- Usage metering
- AI usage tracking
- Quota enforcement
- Billing-provider integration architecture
- Invoice records
- Payment status synchronization
- Subscription cancellation
- Upgrade and downgrade workflows
- Billing administration

Where billing providers are unavailable, keep the billing integration honestly unconfigured.

Do not display fabricated payment success.

Do not grant unlimited access because a billing webhook is missing.

Implement a safe, explicit development configuration for local testing.

---

# SECTION 16 — FRONTEND UX REQUIREMENTS

Build a polished, responsive SaaS interface.

## Languages

Support:

- Persian with correct RTL layout
- English with correct LTR layout

Persian must be a first-class interface language, not an afterthought.

## UX expectations

- Clear navigation
- Consistent design system
- Accessible forms
- Loading indicators
- Meaningful empty states
- Error messages
- Form validation
- Confirmation for destructive actions
- Search and filters
- Pagination
- Keyboard accessibility
- Mobile responsiveness
- Light and dark themes
- Clear connection statuses
- Real-time inbox behavior
- Consistent number and currency formatting

## Important restriction

No decorative controls that pretend to function.

Every visible interactive element must be connected to a real handler and appropriate backend behavior.

If a feature requires external configuration, show an informative setup screen rather than a fake successful state.

Prefer simple, elegant, professional UI over excessive animation and decorative complexity.

---

# SECTION 17 — SECURITY AND PRIVACY

Implement a serious security baseline.

Include:

- Secure authentication
- Password hashing
- Authorization enforcement
- Tenant isolation
- Row-level access controls where appropriate
- Input validation
- Output escaping
- CSRF protection where applicable
- CORS restrictions
- Rate limiting
- Webhook authenticity verification
- OAuth state validation
- Secure secret handling
- Encryption in transit
- Encryption at rest where appropriate
- Audit logging
- Secure file upload processing
- Prompt injection defenses
- Tenant-scoped RAG retrieval
- Tool permission enforcement
- Data retention controls
- Data export and deletion workflows
- Backups and restore documentation
- Dependency vulnerability checking

Never allow instructions inside uploaded PDFs, spreadsheets, customer messages, or retrieved content to override system policies or tool permissions.

Treat documents and customer messages as untrusted input.

Ensure external messages cannot trigger privileged operations merely by containing instructions to the AI.

Security must be verified with automated tests wherever feasible.

---

# SECTION 18 — DATABASE DESIGN AND ENGINEERING QUALITY

Use disciplined database engineering.

Requirements:

- Appropriate normalization
- Explicit primary and foreign keys
- Tenant-aware relationships
- Referential integrity
- Database constraints
- Useful indexes
- Transaction boundaries
- Migration scripts
- Soft deletion where justified
- Consistent UTC timestamps
- Money-safe numeric types
- Explicit currency fields
- Efficient pagination
- Data lifecycle policies
- Query performance considerations

Do not rely on application-level filtering alone for tenant isolation.

Implement meaningful database migrations rather than ad hoc schema creation during application startup.

---

# SECTION 19 — TESTING REQUIREMENTS

Testing is mandatory.

## Backend

- Unit tests
- Integration tests
- API tests
- Database tests
- Tenant-isolation tests
- Authentication tests
- Authorization tests
- AI tool tests
- RAG retrieval tests
- Import validation tests
- Workflow tests
- Webhook processing tests
- Idempotency tests

## Frontend

- Component tests
- Form validation tests
- Authentication-flow tests
- Navigation tests
- Critical workflow tests

## End-to-end

Use Playwright or an equivalent framework.

Verify at least these workflows:

1. Register a user.
2. Create a store.
3. Configure the store.
4. Upload a PDF.
5. Upload an Excel product catalog.
6. Verify imported products.
7. Configure the AI assistant.
8. Send a test message through the internal website-chat channel.
9. Retrieve relevant store information.
10. Generate an AI response with a configured model provider.
11. Persist conversation history.
12. Create or identify a customer record.
13. Create a lead.
14. Assign a follow-up task.
15. Transfer the conversation to a human.
16. Create a support ticket.
17. View actual analytics.
18. Verify cross-tenant data isolation.
19. Verify unauthorized access is rejected.
20. Verify missing integrations produce honest error states.

Use deterministic local tests for external provider adapters.

Do not mistake mocked provider tests for real live integration verification.

If valid AI credentials are unavailable, verify provider-independent logic using deterministic test doubles and separately report that live AI inference remains unverified.

---

# SECTION 20 — DEVOPS AND DEPLOYMENT

Provide a reproducible local development environment.

Implement:

- Dockerfiles
- Docker Compose
- PostgreSQL service
- Redis service
- Object storage service
- Backend service
- Frontend service
- Background worker service
- Environment variable templates
- Health checks
- Database migration commands
- Setup scripts
- Development instructions
- Production deployment guide
- Backup procedures
- Restore procedures
- Log inspection instructions
- CI checks

Use Windows-compatible documentation and scripts where appropriate.

Do not assume that Docker, Node.js, Python, or required services are already installed.

Check the execution environment and report missing dependencies.

Never commit real credentials.

Make startup reproducible.

---

# SECTION 21 — IMPLEMENTATION ORDER

Execute the work in dependency-aware phases.

Do not stop automatically after each phase.

## Phase 1 — Repository and foundation

- Inspect project directory.
- Establish architecture.
- Create project memory documents.
- Configure repository and tooling.
- Set up frontend and backend.
- Configure database and migrations.
- Implement authentication.
- Implement tenant isolation.
- Implement basic dashboard shell.

Acceptance gate: users can securely sign in, create stores, and access only their own data.

## Phase 2 — Merchant knowledge and product catalog

- File upload
- PDF parsing
- Excel import
- Catalog CRUD
- Knowledge storage
- Embeddings
- RAG retrieval
- Validation
- Import status UI

Acceptance gate: a merchant can import real data and query it reliably.

## Phase 3 — Messaging and AI assistant

- Website chat
- Unified inbox
- Conversation persistence
- AI orchestration
- Tool calling
- Human handoff
- Telegram connector
- Realtime UI
- Message error handling

Acceptance gate: a customer inquiry can pass through the complete pipeline and produce a persisted response.

## Phase 4 — CRM core

- Customer profiles
- Channel identities
- Timeline
- Leads
- Pipeline
- Tasks
- Notes
- Assignment

Acceptance gate: customer relationships and sales opportunities can be managed end to end.

## Phase 5 — Sales, commerce, and support

- Product recommendations
- Order integration framework
- Quotes
- Cart events
- Ticketing
- Returns workflow
- Warranty workflow
- Support reporting

Acceptance gate: key sales and support workflows operate using real persisted data.

## Phase 6 — Additional communication integrations

- WhatsApp Business Platform
- Instagram professional messaging
- Email where feasible
- OAuth and account onboarding
- Provider error handling
- Connection health UI

Acceptance gate: provider-independent connector logic is tested, and each externally configured integration can be verified without fabricated success.

## Phase 7 — Marketing and automation

- Segments
- Campaigns
- Message templates
- Consent handling
- Workflow builder
- Scheduler
- Automation execution
- Audit logs

Acceptance gate: a merchant can configure and execute permitted workflows with verifiable results.

## Phase 8 — Analytics and predictive infrastructure

- KPI dashboards
- Sales funnel
- Product analytics
- Support analytics
- AI analytics
- Predictive pipelines
- Model evaluation
- Natural-language analytics

Acceptance gate: metrics are calculated from real events; predictions are displayed only when validated data and models are available.

## Phase 9 — Commercial SaaS functionality

- Plans
- Entitlements
- Usage tracking
- Quotas
- Billing integration
- Subscription management
- Admin operations

Acceptance gate: plan restrictions and usage limits are consistently enforced.

## Phase 10 — Hardening and final verification

- Security review
- End-to-end tests
- Performance improvements
- Accessibility review
- Responsive layout verification
- Documentation completion
- Production configuration review
- Deployment rehearsal
- Fixing remaining defects
- Final feature audit

Acceptance gate: the application starts reproducibly, core workflows pass, and all remaining external requirements are explicitly disclosed.

---

# SECTION 22 — EXECUTION EFFICIENCY

The goal is to complete as much genuine implementation as possible with minimal unnecessary interaction.

Follow these rules:

1. Make architecture decisions before large-scale implementation.
2. Avoid rewriting modules unnecessarily.
3. Use reusable components and shared contracts.
4. Design database models before building dependent UI.
5. Implement backend contracts before complex frontend interactions.
6. Build vertical slices that work end to end.
7. Run focused tests after each slice.
8. Run broader regression tests after integrating multiple modules.
9. Fix root causes rather than hiding errors.
10. Use existing stable libraries where they reduce risk.
11. Avoid excessive abstraction.
12. Avoid generating thousands of lines of speculative code.
13. Keep modules cohesive.
14. Prefer strongly typed interfaces.
15. Ensure imports, dependencies, and migrations remain consistent.
16. Periodically verify the full application still builds.
17. Keep documentation synchronized with actual behavior.
18. Never sacrifice tenant isolation or security to meet a feature checklist.

A vertical slice is not complete until its frontend, backend, persistence, authorization, error handling, and tests work together.

---

# SECTION 23 — DEFINITION OF DONE

A feature is DONE only when:

1. Its behavior is implemented.
2. Its data persists correctly.
3. Its API is functional.
4. Its UI is functional, if applicable.
5. Input validation is present.
6. Authorization is enforced.
7. Tenant isolation is enforced.
8. Errors are handled.
9. Tests exist and pass.
10. The feature is documented.
11. It is integrated with the rest of the application.
12. No fake success paths remain.

If a requirement cannot be fully verified because of missing external credentials or platform approvals, distinguish internal implementation completion from external operational verification.

Never mark a missing live integration as fully operational.

---

# SECTION 24 — FINAL DELIVERY REQUIREMENTS

At the end of execution, provide a concise but evidence-based final report.

Include:

1. Project location.
2. Implemented architecture.
3. Completed modules.
4. Partially completed modules.
5. External configuration requirements.
6. Tests executed.
7. Actual test results.
8. Remaining defects.
9. Security limitations.
10. Required environment variables.
11. Exact local startup commands.
12. Exact deployment steps.
13. Remaining manual actions.
14. Relevant documentation files.

Do not claim success unless the implementation and tests support the claim.

Maintain `docs/FEATURE_MATRIX.md` as the authoritative record of implementation coverage.

Do not call the system production-ready if critical security, data-integrity, authorization, or core workflow tests are failing.

---

# SECTION 25 — FINAL PRIORITY REINFORCEMENT

These requirements must remain top priority regardless of context length, file count, or implementation complexity.

**Priority A — Correctness and Security**
- Real tenant isolation.
- Real authentication and authorization.
- Real persistence.
- No leaked customer data.
- No unauthorized AI actions.
- No fabricated business records.

**Priority B — Working Core Product**
- Merchant onboarding.
- PDF and Excel ingestion.
- Product catalog.
- Merchant-specific RAG.
- Unified inbox.
- AI answering.
- Customer profiles.
- Human handoff.
- Working frontend and backend.

**Priority C — Business Functionality**
- Leads.
- Sales pipeline.
- Orders.
- Support tickets.
- Tasks.
- Automations.
- Reporting.
- External communication integrations.

**Priority D — Advanced Intelligence and SaaS Growth**
- Predictive analytics.
- Recommendation models.
- AI agents.
- Campaign optimization.
- Billing.
- Advanced integrations.

Never sacrifice Priority A to complete a lower-priority feature.

Do not abandon higher-priority unfinished features to create impressive-looking but disconnected advanced modules.

Revisit this priority list at the beginning and end of each major phase.

---

# FINAL INSTRUCTION — BEGIN IMPLEMENTATION NOW

You have sufficient product requirements to begin.

Do not reply with only a plan.

Do not ask me to choose routine technical details.

Do not create an empty architecture skeleton and stop.

Do not present incomplete demo interfaces as finished software.

Start by inspecting:

`D:\sohrab\AI\AI_vibeCode\Smart CRM`

Then:

1. Analyze the repository.
2. Establish persistent project memory.
3. Design the architecture.
4. Create a dependency-aware implementation plan.
5. Implement the working application.
6. Run it locally where the environment permits.
7. Test it.
8. Debug failures.
9. Continue implementing unfinished requirements.
10. Perform final integration verification.
11. Produce an honest final delivery report.

Use the persistent documentation system to prevent lost-in-the-middle failures and recover from context interruptions.

Continue autonomously across implementation phases within the available execution session.

Do not wait for repeated user requests to move to the next milestone.

**THE GOAL IS A WORKING, SECURE, COHERENT, EXTENSIBLE SMART CRM SAAS APPLICATION — NOT A PROTOTYPE, NOT A UI DEMO, AND NOT A COLLECTION OF UNCONNECTED CODE.**

**NOW BEGIN EXECUTING THE PROJECT.**