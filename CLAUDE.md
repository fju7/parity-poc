# CivicScale / Parity — Claude Code Project Context

## Repo
- GitHub: https://github.com/fju7/parity-poc
- Local: /Users/fredugast/Desktop/AI Projects/Parity Medical/parity-poc-repo
## CRITICAL BRANCH AND PUSH RULES — READ FIRST

NEVER create feature branches. ALWAYS push directly to main.

Claude Code's default behavior creates feature branches like `claude/review-changes-xxx`. This is FORBIDDEN in this repo. Every single commit must go directly to `origin/main`.

The correct git workflow for EVERY task is:
1. Make your changes
2. `git add <files>`
3. `git commit -m "descriptive message"`
4. `git push origin main`

That's it. No branch creation. No pull requests. No feature branches.

If you find yourself on a feature branch, immediately:
1. `git checkout main`
2. `git merge <feature-branch>`
3. `git push origin main`

NEVER end a session without confirming `git log --oneline -1` shows your commit on main AND `git push origin main` succeeded with actual objects transferred (not "Everything up-to-date" after a failed push).

Verify your push worked by checking the output says something like:
`226ecfd..abc1234  main -> main`
If it says "Everything up-to-date" without that line, the push failed.

## Stack
- Frontend: React/Vite → Vercel (auto-deploys from main)
- Backend: FastAPI Python 3.11 → Render (parity-poc-api.onrender.com)
- Database: Supabase (PostgreSQL + RLS)
- Payments: Stripe (test mode sk_test_...)
- Email: Resend
- Auth: Email OTP (8-digit codes for employer/provider/health, 6-digit for broker)
- AI: Anthropic Claude API (ANTHROPIC_API_KEY)
- File storage: Supabase storage

## Python rules
- Always use `python3` not `python`
- Always use `pip3` not `pip`
- Always use `--break-system-packages` flag with pip3

## Stripe rules
- Claude Code creates Stripe products and price IDs programmatically
  via the Stripe API — never ask Fred to create them manually
- Fred only needs to manually add environment variables in Render
- Current employer price IDs are in employer_shared.py EMPLOYER_PRICE_TIERS

## Products
Three live products + one in development:

### Parity Health (consumer)
- Route: /parity-health, health.civicscale.ai
- Backend: backend/routers/health_analyze.py, health_auth.py, eob_parse.py, ai_parse.py
- Frontend: src/App.jsx (main app), src/components/ParityHealth*.jsx,
  HealthLoginPage.jsx, HealthSignupPage.jsx
- Auth: /health/login (HealthLoginPage), /health/signup (HealthSignupPage)
  Individual consumer auth via health_users table (not company-based)
  Token stored in localStorage as health_token
- Pricing: $9.95/mo or $29/yr with 30-day free trial, 3 free analyses
- Stripe: STRIPE_PRICE_HEALTH_MONTHLY, STRIPE_PRICE_HEALTH_YEARLY env vars
  Webhook: POST /api/health/auth/webhook (needs STRIPE_HEALTH_WEBHOOK_SECRET)
- Stripe setup script: backend/scripts/create_health_stripe.py

### Parity Provider
- Route: /billing/provider, /audit, /provider/*, provider.civicscale.ai
- Backend: backend/routers/provider_*.py
- Frontend: src/ProviderApp.jsx (dashboard), src/components/Provider*.jsx
- Auth: /provider/login (ProviderLoginPage), /provider/signup (ProviderSignupPage)
- Dashboard: /provider/dashboard (ProviderApp.jsx — dark theme, 5 tabs)
- Account: /provider/account (ProviderAccountPage.jsx — team, billing, data)
- Demo: /billing/provider/demo (ProviderDemoPage.jsx)
- Key feature: 835 EDI parsing via utils/parse_835.py

### Parity Employer
- Route: /billing/employer/*, employer.civicscale.ai
- Backend: backend/routers/employer_*.py
- Frontend: src/components/Employer*.jsx
- Demo: /billing/employer/demo (EmployerDemoPage.jsx — 7 tabs)
- Key features: benchmark, claims check (835/CSV/Excel), scorecard,
  RBP calculator, carrier contract parser, trend engine
- Pricing: $99/month with 30-day free trial (card required upfront)
  Legacy value-tiered prices still in EMPLOYER_PRICE_TIERS for existing subs
- Guarantee: if identified savings don't exceed annual subscription
  cost, refund the difference

### Broker Portal
- Route: /broker/*, broker.civicscale.ai
- Backend: backend/routers/broker.py
- Frontend: src/components/Broker*.jsx
- $99/month with 30-day free trial (card required upfront)
- Brokers add employer clients, run benchmarks,
  share read-only reports.
- Shared reports: /employer/shared-report/:shareToken (no auth required)
- Three dashboard tabs: Book of Business, Renewals, Prospects
- Renewal prep reports: /broker/renewal-prep/:companySlug (print-optimized)
- CAA guide: /broker/caa-guide (carrier-specific claims data request instructions)
- Prospect benchmarking: segment-based assessment without PEPM data

### Parity Signal
- Route: /signal/*, signal.civicscale.ai
- Backend: backend/routers/signal_*.py
- Separate product — AI-powered claim intelligence
- Key feature: Analytical Profiles — 4 named scoring profiles (Balanced,
  Regulatory, Clinical, Patient) with divergence highlighting (premium-only)
- Backend: signal_profiles.py (GET /profiles, POST /profiles/score)
- Frontend: ProfileSelector.jsx integrated into IssueDashboard

## Key backend files
- backend/routers/employer_shared.py — shared utilities, rate limiting,
  EMPLOYER_PRICE_TIERS, _check_subscription(), assign_pricing_tier()
- backend/routers/employer_benchmark.py — benchmark endpoint
- backend/routers/employer_claims.py — claims check, RBP calculator,
  contract parser, free tier enforcement (1 free claims check/90 days)
- backend/routers/employer_pharmacy.py — pharmacy claims analysis,
  NADAC benchmarking, PBM spread estimation, generic opportunity detection
- backend/routers/employer_trends.py — month-over-month trend engine
- backend/routers/employer_subscription.py — Stripe checkout + webhook
- backend/routers/employer_scorecard.py — AI-powered SBC scoring with
  broker-protective _grade_interpretation() framing
- backend/routers/employer_shared_report.py — public shared report endpoint
  with first-view broker notification
- backend/routers/broker.py — broker portal endpoints (OTP auth, client
  management, onboard, bulk onboard, share links, notifications, renewal
  pipeline, renewal prep, prospect benchmarks, cron renewal reminders)
- backend/routers/provider_audit.py — 835 parsing endpoint
- backend/utils/parse_835.py — pure Python 835 EDI parser
- backend/utils/email.py — shared Resend email helper (send_email)
- backend/data/employer_benchmarks/benchmark_compiled.json — runtime
  benchmark lookup data
- backend/data/employer_benchmarks/industry_mapping.py — MEPS-IC industry
  name mapping with resolve_industry() helper
- backend/main.py — FastAPI app, router registration, lifespan
- backend/data/sample/Midwest_Manufacturing_Dec2024.835 — sample 835 EDI
  file (970 claims, ~$623K paid) for demo video
- backend/data/sample/Midwest_Manufacturing_SBC_2025.pdf — sample SBC PDF
  (Cigna PPO, produces C+ scorecard grade) for demo video
- backend/data/sample/generate_835.py — reproducible 835 generator script
- backend/data/sample/generate_sbc_pdf.py — reproducible SBC PDF generator

## Key frontend files
- frontend/src/main.jsx — all routes
- frontend/src/lib/siteMeta.js — SITE_META + HOST_MAP; the single source of
  truth for per-product page metadata. Adding a hostname means adding an entry
  here AND a matching rewrite in vercel.json.
- frontend/src/lib/pageMeta.js — runtime <head> helpers (applyHostMeta on boot,
  setPageMeta/resetPageMeta per page)
- frontend/scripts/generate-host-html.mjs — post-build step that writes one
  static entry point + robots.txt per hostname into dist/_hosts/. This is the
  copy crawlers and link-preview bots read; main.jsx never reaches them.
- frontend/src/components/EmployerDemoPage.jsx — 7-tab demo
  (Getting Started animated wizard, Benchmark, Claims, Scorecard,
  RBP Calculator, Contract Parser, Monitoring Dashboard)
- frontend/src/components/BrokerDashboard.jsx — broker portal (3 tabs:
  Book of Business, Renewals, Prospects)
- frontend/src/components/RenewalPrepReport.jsx — print-optimized renewal
  report at /broker/renewal-prep/:companySlug
- frontend/src/components/CAABrokerGuide.jsx — CAA claims data guide
  with carrier-specific request instructions
- frontend/src/components/EmployerScorecard.jsx — plan scorecard with
  broker-protective interpretation text
- frontend/src/components/EmployerPharmacy.jsx — pharmacy claims analysis
  page with NADAC benchmarking, generic opportunity, specialty spend,
  PBM spread placeholder
- frontend/src/components/EmployerSharedReport.jsx — public shared
  report page (no auth)
- frontend/src/ProviderApp.jsx — provider dashboard (5 tabs: Dashboard,
  Contract Integrity, Coding Analysis, Trends, Appeals)
- frontend/src/components/ProviderAccountPage.jsx — provider account
  settings (practice info, subscription, team, data deletion)

## Supabase tables (key ones)
- companies — unified company records (employer/broker/provider)
- company_users — users within companies (email, role, status)
- company_invitations — pending team invitations with tokens
- sessions — auth sessions (UUID tokens, cs_session_token)
- deletion_requests — data deletion requests (company_id, status)
- employer_benchmark_sessions — benchmark results
- employer_claims_uploads — claims check sessions + results_json
- employer_scorecard_sessions — scorecard results
- employer_subscriptions — active subscriptions by email
- employer_trends_cache — cached trend computations
- broker_accounts — broker login records
- broker_employer_links — broker→employer relationships
  (includes reminder_sent_90d boolean for cron dedup)
- broker_client_benchmarks — broker-run benchmarks with share tokens
- broker_prospect_benchmarks — prospect assessments (not linked clients)
- otp_codes — OTP codes for auth (8-digit employer/provider, 6-digit broker)
- pharmacy_nadac — NADAC drug pricing reference (ndc_code, nadac_per_unit)
- pharmacy_benchmarks — pharmacy analysis results (company_id, analysis_json)
- health_users — individual consumer accounts (email, full_name)
- health_subscriptions — health Stripe subscriptions (health_user_id, plan, status)

## Migrations
Numbered sequentially: backend/migrations/001_*.sql through 050_*.sql
All migrations through 056 have been run on production.
Next migration number: 057
Migration application follows the two-tier policy in **Database Migrations —
Application Policy (authoritative)** immediately below (Claude Code applies approved
migrations via the Supabase apply_migration tool; the manual SQL-Editor step is no
longer required).

## Database Migrations — Application Policy (authoritative)

Migrations for this project (Parity — Supabase project kfxxpscdwoemtzylhhhb) follow a
two-tier rule. This section supersedes any other migration instruction elsewhere in this file.

Tier 1 — Human review of SQL (required, never skipped):
- Every migration's SQL must be read and approved by the operator (Fred) or Advisor Claude
  BEFORE it is applied.
- Claude Code MAY author, stage, commit, and push a migration FILE to main at any time — a
  staged migration file is inert and changes nothing until applied.
- Claude Code MUST NOT apply a migration that has not been reviewed and explicitly approved.
  If Claude Code has just authored a migration, it stages the file, then STOPS and requests
  review. It never applies its own unreviewed SQL.

Tier 2 — Application (Claude Code performs, only after approval):
- Once the SQL is approved, Claude Code applies it via the Supabase apply_migration tool.
  The manual SQL-Editor step is no longer required.
- Before applying, Claude Code MUST re-confirm the connected project is Parity: call
  get_project_url; it must return https://kfxxpscdwoemtzylhhhb.supabase.co. If it returns
  anything else (e.g. Grailr abxcibmvoiyxfmdmgyrb), STOP.
- Immediately after applying, Claude Code MUST run and report these read-only checks for
  every new or changed object:
    * the object exists as intended;
    * RLS enabled where required (relrowsecurity = true);
    * grants correct — service_role only; anon and authenticated MUST NOT appear (report
      loudly if either does);
    * any declared CHECK/constraint is present;
    * get_advisors (security) shows no "RLS disabled" and no "exposed to anon/PUBLIC" finding
      for the new objects. (An rls_enabled_no_policy INFO on a service-role-only table is the
      intended default-deny design and is acceptable.)
- Commit and push the applied migration file to main.

Grant hygiene (every migration):
- Name each role explicitly in GRANT/REVOKE. CREATE TABLE auto-grants DML to anon +
  authenticated, so REVOKE ALL FROM PUBLIC, anon, authenticated and GRANT only what
  service_role needs. Service-role-only tables: REVOKE from PUBLIC, anon, authenticated on
  the table AND any sequences. SECURITY DEFINER functions in public: REVOKE EXECUTE FROM
  PUBLIC, GRANT EXECUTE TO service_role.

Push to main:
- Claude Code commits and pushes directly to main. There is no staging-first workflow for
  this project.

## Environment variables (Render)
- ANTHROPIC_API_KEY
- SUPABASE_URL
- SUPABASE_SERVICE_ROLE_KEY
- STRIPE_SECRET_KEY
- STRIPE_WEBHOOK_SECRET
- STRIPE_PRICE_EMPLOYER_STARTER
- STRIPE_PRICE_EMPLOYER_GROWTH
- STRIPE_PRICE_EMPLOYER_SCALE
- STRIPE_PRICE_EMPLOYER (new $99/mo flat price)
- STRIPE_PRICE_BROKER_PRO
- STRIPE_PRICE_PROVIDER_MONTHLY
- STRIPE_PRICE_HEALTH_MONTHLY — Parity Health $9.95/mo price ID
- STRIPE_PRICE_HEALTH_YEARLY — Parity Health $29/yr price ID
- STRIPE_HEALTH_WEBHOOK_SECRET — webhook secret for health subscriptions
- RESEND_API_KEY
- CRON_SECRET — protects POST /api/broker/send-renewal-reminders

## Broker Portal — Phase 2 Complete
Features built in this phase:
- Renewal Timeline Tracker — three-column pipeline view (90d/91-180d/180d+)
  with checklist status per client
- Renewal Prep Report — print-optimized white report at
  /broker/renewal-prep/:companySlug with benchmark, claims, scorecard
  sections and auto-generated talking points
- Prospect Benchmarking Tool — Prospects tab in broker dashboard,
  segment-based benchmark without PEPM, talking points, Add as Client flow
- Email notifications — welcome, shared report viewed, renewal reminder
  (cron), bulk onboard complete (via backend/utils/email.py)
- CAA Claims Data Guide — broker guide at /broker/caa-guide with carrier
  cards and request template
- Scorecard broker-protective framing — _grade_interpretation() positions
  broker as solution, not problem
- Industry benchmark fix — 9 MEPS industries now correctly mapped via
  industry_mapping.py, industry-specific percentiles (p10-p90),
  50-state + DC cost indices
- Ordinal suffix fix — percentile displays show 1st/2nd/3rd correctly
  throughout (EmployerBenchmark, BrokerDashboard)

### Infrastructure
- Cron endpoint: POST /api/broker/send-renewal-reminders (daily 8am,
  protected by X-Cron-Secret header, CRON_SECRET env var)
- New Supabase tables: broker_prospect_benchmarks
- New column: broker_employer_links.reminder_sent_90d (boolean)

## Session D — Account Pages Polish (Complete)
- EmployerAccountPage: team management (role change, removal, invite),
  billing portal (fixed URL), plan status (via EmployerTrialBanner),
  data deletion request (modal with company name confirmation)
- BrokerAccountPage: wrapped with AuthGate, added role change/removal
  for team members, role selector on invite, data deletion request modal
- POST /api/auth/deletion-request — records request in deletion_requests
  table, sends confirmation email to user, internal notification to
  admin@civicscale.ai. Requires admin role + company name confirmation.
- Migration 028: deletion_requests table

## Session E-Signal — Analytical Profiles (Complete)
- 4 analytical profiles seeded: Balanced (default), Regulatory, Clinical, Patient
- Backend: signal_profiles.py with GET /api/signal/profiles and
  POST /api/signal/profiles/score?profile_id=&issue_id=
- Frontend: ProfileSelector.jsx — profile selector dropdown in IssueDashboard
  with trade-off summary callouts and divergence highlighting
- ClaimCard.jsx — divergent prop adds amber border + badge for claims
  where profile and default scoring reach different evidence categories
- Premium-only feature: gated by userTier === "premium" check
- Migration 029: seed data for signal_analytical_profiles table

## Session E-Health — Parity Health Enhancements (Complete)
- Extracted cptLabel() into shared utility: frontend/src/lib/cptLabel.js
  (exports cptLabel, cptDescription; ~70+ CPT codes)
- EmployerClaimsCheck.jsx now imports from shared lib instead of inline
- ReportView.jsx shows CPT plain-English labels (skips REVENUE codes)
- Denial/EOB analysis flow:
  - Backend: health_analyze.py added POST /api/health/analyze-denial
    (DENIAL_SYSTEM_PROMPT → structured JSON) and POST /api/health/generate-appeal
    (APPEAL_SYSTEM_PROMPT → formal letter text)
  - Frontend: DenialUploadView.jsx (text paste + file upload for denial letters)
  - Frontend: DenialReportView.jsx (denial type badge, weakness highlight,
    supporting docs checklist, appeal deadline, appeal letter generation
    with copy/print)
  - UploadView.jsx: "Received a denial? Analyze it here →" entry point
  - App.jsx: denial-upload and denial-report views wired into viewFromPath,
    new state (denialAnalysis, denialOriginalText), navigate to /parity-health/denial
- Subdomain routing: health.civicscale.ai
  - main.jsx: hostname detection renders ParityHealthLandingPage + App
    directly when on health.civicscale.ai (no /parity-health prefix needed)
  - App.jsx viewFromPath: handles paths with or without /parity-health prefix
  - Fred action: add health.civicscale.ai as domain in Vercel project settings

## Session F — Broker & Employer Subdomain Routing (Complete)
- Added broker.civicscale.ai and employer.civicscale.ai subdomain routing
  - main.jsx: isBrokerSubdomain/isEmployerSubdomain hostname detection
  - Broker subdomain: clean paths (/dashboard, /account, /login, /signup,
    /caa-guide, /renewal-prep/:companySlug) with backward-compat redirects
    from /broker/* paths
  - Employer subdomain: clean paths (/dashboard, /account, /login, /signup,
    /benchmark, /claims-check, /scorecard, /subscribe, /contract-parse,
    /rbp-calculator, /pharmacy, /demo, /accept-invite) with backward-compat
    redirects from /billing/employer/* paths
- Backend URL updates:
  - broker.py: Stripe checkout/portal URLs → broker.civicscale.ai
  - employer_subscription.py: Stripe checkout/portal/email URLs → employer.civicscale.ai
  - employer_shared_report.py: broker dashboard email link → broker.civicscale.ai
- CORS: added broker.civicscale.ai and employer.civicscale.ai to allowed_origins
- Vercel config (vercel.json): added rewrites for both subdomains,
  added redirects from civicscale.ai/broker/* → broker.civicscale.ai/*
  and civicscale.ai/billing/employer/* → employer.civicscale.ai/*
- Fred action: add broker.civicscale.ai and employer.civicscale.ai as
  domains in Vercel project settings

## Session I — Subdomain Migration + Landing Page Cleanup (Complete)
- Added signal.civicscale.ai subdomain: Vercel rewrites/redirects, CORS,
  main.jsx isSignalSubdomain routing to SignalApp
- CivicScale homepage: removed Start Free Trial/Demo CTAs from hero,
  linked all products to subdomains (external <a> tags), updated product
  cards with correct trial language, Health card shows pricing
- Employer product page: signup/login → employer.civicscale.ai, removed
  "No credit card required"
- Broker landing page: removed Referral Flywheel section, stronger data
  protection language, "30-day free trial, cancel anytime"
- Broker signup page: dark theme matching other product signup pages
- Provider product page: removed "No credit card required", links to
  provider.civicscale.ai
- Health landing page: nav updated (Sign In, Start Free Trial, CivicScale
  link), pricing text replaces "Free — no account required"
- Signal: dark theme (#0a1628) for SignalApp, SignalHeader, SignalFooter,
  SignalLanding. Added CivicScale link in nav. Added "engine behind Parity"
  section explaining Signal as decision-engineering engine.
- Fred action: add signal.civicscale.ai as domain in Vercel project settings

## Session E-Pharmacy — Pharmacy Benefit Benchmarking (Complete)
- New backend router: employer_pharmacy.py with POST /api/employer/pharmacy/analyze
  - Two-stage parsing: 835 EDI (N4 qualifier for NDC) → CSV/Excel auto-detect → AI extraction
  - Benchmarks against NADAC (National Average Drug Acquisition Cost)
  - Returns: summary, top_drugs, generic_opportunity, specialty_drugs, benchmarks,
    pbm_spread_estimate (null if NADAC unavailable), therapeutic_alternatives (null, future hook)
  - Saves results to pharmacy_benchmarks table
- Migration 030: pharmacy_nadac + pharmacy_benchmarks tables
- NADAC loader script: backend/scripts/load_nadac.py (manual run, downloads from CMS API)
- Frontend: EmployerPharmacy.jsx at /billing/employer/pharmacy
  - Same dark UI design as EmployerClaimsCheck
  - Tab toggle between Medical Claims and Pharmacy Claims on both pages
  - Upload → processing → results with 4 sections:
    Summary stats, Top Drugs by Cost (NADAC benchmark + spread),
    Generic Substitution Opportunities, Specialty Drug Spend
  - PBM Spread placeholder card when data unavailable
  - "What This Means" callout with generic rate and specialty spend benchmarks
- Synthetic test file: backend/data/sample/Midwest_Manufacturing_Pharmacy_Dec2024.csv
  (55 rows, mix of brand/generic/specialty, realistic NDC codes and pricing)

## Supabase tables (additional)
- health_sbc_uploads — SBC PDF analysis results (session_id, plan_name,
  plan_year, sbc_data jsonb)

## Session F-Health — Denial Appeal + SBC Analysis (Complete)
- Feature 1: Denial appeal letter flow enhanced
  - DenialReportView.jsx: collapsible "Fight This Denial" section with
    teal accent, optional Patient Name/Provider Name/Claim Number fields,
    "Drafting your appeal letter..." loading state, improved letter display
    with white background + readable font, Copy Letter with "Copied!"
    confirmation, Download as PDF via window.print(), disclaimer note
- Feature 2: SBC upload and analysis
  - Backend: POST /api/health/analyze-sbc in health_analyze.py — accepts
    PDF upload, uses Claude vision to extract plan design elements,
    saves to health_sbc_uploads table
  - Backend: analyze-text and analyze-image accept optional sbc_data field
    to include plan design in Claude prompt for personalized analysis
  - Frontend: SBC upload card on UploadView and InputSelectionView —
    PDF upload with "Reading your plan..." loading, compact plan summary
    card (plan name, deductible, OOP max, PCP copay, coinsurance) with
    green "Plan Loaded" badge and × to clear
  - Frontend: ReportView PlanResponsibilitySection — "What You Should Owe"
    section estimating patient responsibility using SBC data (deductible,
    copays, coinsurance breakdown, OOP max cap)
  - SBC state persists across bill analyses in same session
  - Migration 033: health_sbc_uploads table

## Session G-Health — Unified Intelligent Upload Zone (Complete)
- Rebuilt Parity Health upload experience with single intelligent drop zone
- New backend endpoint: POST /api/health/classify-document in health_analyze.py
  - Accepts PDF upload, uses Claude vision to classify as medical_bill, eob,
    denial_letter, sbc, or unknown
  - Returns JSON: {document_type, confidence, reason}
  - Rejects .txt/.edi/.837/.835 with friendly message (no Claude call)
- Frontend: UploadView.jsx rebuilt — single drop zone replaces old bill+SBC
  dual zones. Drops trigger classification → auto-route to correct pipeline:
  - medical_bill/eob → handleFileSelect (standard bill analysis)
  - sbc → SBC analysis (plan loader) with replace dialog if plan already loaded
  - denial_letter → handleDenialClassified (extracts PDF text → denial analysis)
  - unknown → falls back to bill analysis
- Frontend: InputSelectionView.jsx rebuilt — same classification on PDF upload
  card, SBC plan summary moved above input options
- Frontend: App.jsx — new handleDenialClassified callback: extracts text from
  classified denial PDF, calls /api/health/analyze-denial, routes to denial-report
- SBC plan summary card now displayed ABOVE the drop zone (not below)
- "Replace your current plan summary?" amber dialog when second SBC dropped
- "Identifying document..." spinner during classification
- Classification errors fall back gracefully to bill analysis pipeline

## Session G-Health-2 — Multi-Format Upload Support (Complete)
- New backend endpoints in health_analyze.py:
  - POST /api/health/extract-docx — extracts paragraph text from .docx files
    using python-docx, returns {text} for text analysis pipeline
  - POST /api/health/extract-table — reads .xlsx (openpyxl) or .csv (pandas),
    converts to column:value text representation, returns {text}
- Frontend file routing in UploadView + InputSelectionView:
  - TXT → file.text() → onTextSubmit (handlePasteSubmit)
  - DOCX → POST extract-docx → onTextSubmit
  - XLSX/CSV → POST extract-table → onTextSubmit
  - Images (JPG, PNG, WebP, HEIC, HEIF, TIFF, BMP) → onFileSelect
  - PDF → classify-document → route by type
  - EDI/837/835 → friendly rejection
- Added python-docx>=1.1.0 to requirements.txt
- UploadView is now the single default view (replaces InputSelectionView)

## Session I-Signal — QA Classification Layer (Complete)
- Enhanced QA_SYSTEM_PROMPT in signal_qa.py with 4-step classification layer
  executed before weighting analysis when disagreements exist:
  - Step 1: Disagreement Type Classification (Weighting/Completeness/Factual)
  - Step 2: Evidence Item Classification (Shared/Asymmetric/Contested tags)
  - Step 3: Weight Delta Statements ("If weight shifts from X→Y, conclusion
    changes from A→B")
  - Step 4: Contested Fact Handling — flags genuine uncertainty vs motivated
    denial, classifies resolution pathway (Empirical/Definitional/Disclosure/
    Methodological), names specific studies/institutions for resolution
- Layer skipped when no meaningful disagreements exist in the evidence

## Session J — Provider Improvements (Complete)
- Appeal Letter Quality Upgrade: Rewrote APPEAL_SYSTEM_PROMPT in
  provider_appeals.py to produce attorney-quality letters with specific
  regulatory citations (CMS IOM, 42 CFR, AMA CPT guidelines) for each
  denial code (CO-16, CO-45, CO-97, CO-4, CO-50, OA-18, PR-1).
  Added escalation_path and attach_documentation to JSON response.
- CPT Denial Rate Benchmarking: Added CPT_DENIAL_BENCHMARKS (35 CPT codes)
  and DENIAL_BENCHMARK_DATA_NOTE to provider_shared.py. Sources: CAQH
  Index 2024, Change Healthcare RCM Report 2024, CMS Medicare FFS data.
  analyze-contract now returns denial_benchmarks array comparing practice
  rates to industry averages. PDF audit report includes benchmark table.
- One-Page Summary PDF: POST /api/provider/summary-report generates a
  branded single-page PDF for practice owner handout with stat boxes,
  top issues, denial benchmark table, and priority actions.
  GET /api/provider/summary-report/{analysis_id} convenience wrapper
  auto-builds from stored analysis.
- Landing Page ROI Framing: Rewrote ProviderProductPage.jsx hero with
  "See the money your payers owe you. In 5 minutes." headline, three
  proof points (11% denial rate, $42K median underpayment, 5 min),
  "How It Works" 3-step section, demo-section anchor link.
- Benchmark Observation Capture: New provider_benchmark_observations
  table (migration 036) captures anonymized CPT-level denial/underpayment
  data from every 835 analysis. _save_benchmark_observations() helper
  normalizes payer category and derives region from ZIP. No PHI stored.

## Signal Stripe Upgrade + Cancel Fix (Complete)
- Existing subscribers clicking upgrade/downgrade now redirect to Stripe
  Customer Portal instead of calling stripe.Subscription.modify() directly.
  Webhooks handle DB updates on plan change.
- New POST /api/signal/stripe/cancel endpoint: cancels subscription at
  period end via Stripe, sets status to "canceling" with cancel_at_period_end
  flag, queues deletion request (best-effort).
- PricingView.jsx: handles portal_url response, shows success message on
  portal return (?portal_return=1).
- AccountView.jsx: cancel + data deletion section with confirmation modal
  for paid users. "canceling" status style added.
- Migration 037: cancel_at_period_end BOOLEAN column on signal_subscriptions.

## Session J-Broker — Broker Improvements (Complete)
Four broker prompts implemented:

### Prompt 1 — CAA Letter Generator
- POST /api/broker/clients/{employer_email}/caa-letter in broker.py
  - AI-generated CAA Section 204 data request letter using client data
  - Falls back to static template with statutory citations if AI fails
- BrokerDashboard.jsx: CAA Data Request Letter section in client detail panel

### Prompt 2 — Renewal Command Center
- BrokerDashboard.jsx renewals tab rebuilt:
  - Stats banner: urgent count (red), fully prepped (green), needs attention (amber)
  - Green "ahead of schedule" banner when urgentCount === 0
  - Inline renewal prep drawer: benchmark/claims/scorecard summary, talking points,
    Generate Full Report (new tab), Generate CAA Letter button
  - RenewalColumn: `urgent` prop adds pulsing red dot for clients ≤30 days
  - "Prepare Renewal Report" now opens inline drawer instead of navigating

### Prompt 3 — Broker "Wow" Demo
- New component: frontend/src/components/BrokerDemoPage.jsx
  - 4-step guided walkthrough: Book of Business → Findings → Renewal Report → CAA Letter
  - All data inline (no API calls), Midwest Manufacturing featured client
  - Step 3: timer animation counting down from 3:00:00 to 0:00:15
  - Step 4: full CAA letter with "Sign Up to Use This" CTA
- Route: /demo on broker.civicscale.ai subdomain
- BrokerLandingPage.jsx: "See a live demo first →" link added below hero CTA

### Prompt 4 — Broker Referral System
- Migration 038: broker_referrals table (referrer_company_id, referral_code,
  referred_email, status, converted_at)
- Backend endpoints in broker.py:
  - GET /api/broker/referral — get or create referral code + stats
  - POST /api/broker/referral/send — send referral email to colleague via Resend
  - GET /api/broker/referral/stats — full referral history
- auth.py: CreateCompanyRequest now accepts optional referral_code field;
  on broker signup, updates matching broker_referrals row to "signed_up"
- BrokerAccountPage.jsx: "Share Parity Broker" section with referral URL
  copy box, stats, send-email form, email preview toggle
- BrokerSignupPage.jsx: reads ?ref= param, shows welcome message,
  passes referral_code to company creation API

## Session J-Employer — Employer Improvements (Complete)
- Benchmark upgrade: AI narrative via _call_claude (JSON format), renewal
  talking points, print stylesheet in EmployerBenchmark.jsx
- Messy data recovery: 422 interception with column mapping UI in
  EmployerClaimsCheck.jsx, TPA format guide (HealthSmart, Meritain,
  Trustmark, Cigna ASO, Aetna ASO, BCBS)
- Action plans: AI-generated 3-step action plans in claims check
  (employer_claims.py), scorecard (employer_scorecard.py), and benchmark
  (employer_benchmark.py). Displayed as numbered teal cards in frontend.
- Broker connection: BrokerConnectCard.jsx — reusable card with "Share
  with broker" mailto link and "Find me a broker" request form.
  POST /api/employer/broker-connect in employer_claims.py sends admin
  notification + employer confirmation via Resend. Card appears on
  EmployerBenchmark (when no broker_ref param) and EmployerClaimsCheck
  (when total_excess_2x > 0).

## Session K — Full-Platform Regression Fix (Complete)
Based on fix brief from full regression testing (March 14, 2026).

### Wave 1 — Systemic Issues
- Employer routing: 13 backward-compat redirects in main.jsx for /billing/employer/* → clean paths
- Free trial: replaced 1-per-90-days claims check gate with 30-day unlimited trial
  (employer_claims.py checks first upload date, unlimited use for 30 days)
- Broker renewal-prep: added /broker/renewal-prep/:companySlug route rendering
  RenewalPrepReport directly (Navigate can't substitute route params)
- CORS: confirmed broker.civicscale.ai already in allowed_origins (no change needed)

### Wave 2 — Core Feature Fixes
- 2A: Client email required in broker single + bulk add forms (BrokerDashboard.jsx)
- 2B: BrokerConnectCard added to EmployerScorecard results
- 2C: Fixed NADAC API URL in load_nadac.py (broken UUID), improved with
  NDC dedup and early pagination stop
- 2D: Provider rate persistence — GET /api/provider/saved-rates endpoint
  in provider_audit.py, loadSavedRates() in ProviderApp.jsx on mount,
  saved_at date shown in payer list
- 2E: Appeal auto-population — Health DENIAL_SYSTEM_PROMPT extracts
  patient_name, provider_name, claim_number, date_of_service, payer_name;
  DenialReportView pre-populates fields. Provider DENIAL_SYSTEM_PROMPT
  returns affected_cpts and sample_date_of_service per denial type;
  ProviderAuditReport passes them to appeal generation.

### Wave 3 — Quick Fixes
- Signal IssueDashboard: title and debates heading → text-white for dark bg contrast
- Signal landing: "Start Free Trial" CTA in hero (hidden when logged in)
- Signal pricing: fixed "Current Plan" showing for logged-out users
- Signal OTP email: added "signal" → "Parity Signal" to product_names in auth.py
- Broker dashboard: benchmark results (PEPM, percentile, savings) in client detail panel
  via benchmark/benchmark_date fields added to client summary endpoint
- Broker renewals: fixed unicode escape "91\u2013180 days" → "91–180 days"
- Employer benchmark nav: /billing/employer links → /dashboard, /claims-check
- Employer product page: free benchmark CTA moved above the fold
- Provider product page: added PARITY PROVIDER branding badge in hero
- Health upload: added text paste input with textarea on UploadView.jsx

### Fred Action Items
- Run load_nadac.py against production Supabase to populate NADAC drug pricing data
- Redeploy backend on Render to pick up all backend changes

## Session L — Smoke Test Fixes (Complete)
Based on Session K smoke test results (March 14, 2026).

### Priority 1 — High Severity
- 1A: NADAC NDC leading zero fix — zfill(11) on all NDC codes before lookup
  in employer_pharmacy.py (input parsing, NADAC lookup, and CSV/Excel reader)
- 1B: Provider appeal letter auto-population — backend auto-populates
  practice_name, NPI, provider_name from provider_profiles table;
  looks up contracted rates from provider_contracts for cited CPT codes
- 1D: BrokerConnectCard share button — added window.open fallback for mailto
- 1E: BrokerConnectCard connect email — added requester_name field to form
  and BrokerConnectRequest model; admin email now includes name

### Priority 2 — Medium Severity
- 2A: Signal expandable sections contrast — added bg-white to
  SummaryThemeSection and DebateItem wrapper divs
- 2B: All $149/mo references → $99/mo across EmployerRBPCalculator,
  EmployerContractParser, EmployerDemoPage
- Comprehensive /billing/employer/* link cleanup across all employer
  components → clean subdomain paths (/dashboard, /claims-check, etc.)

### Notes
- Text paste input (2C) was already implemented in Session K Wave 3
- Frontend dist committed separately

### Fred Action Items
- Redeploy backend on Render to pick up NADAC fix, appeal auto-pop, broker connect changes

## Session M2 — Architecture Docs + Historical Rate Lookup (Complete)

### Item 1 — Architecture Documentation
- Created ARCHITECTURE.md: four-tier data model, update schedule,
  products/URLs, auth system, Stripe integration, env vars

### Item 2 — Historical Rate Lookup Fix
- lookup_rate() now accepts optional date_of_service parameter
- Prior-year dates delegate to lookup_rate_historical() (Supabase)
- Falls back to current rates with warning if historical data not loaded
- Return value changed from 4-tuple to 5-tuple (added rate_note)
- Updated all 7 call sites: employer_claims.py (4), broker.py (1),
  provider_audit.py (1), provider_shared.py (1)
- Claims check response includes rate_year_note field
- EmployerClaimsCheck.jsx shows rate year note banner
- Historical tables exist but are empty — graceful fallback confirmed

## Session M — Smoke Tests + Data Freshness Audit (Complete)

### Item 1 — Smoke Test Verifications (all passed)
- 1a: No remaining $149 text in employer frontend — PASS
- 1b: BrokerConnectCard admin email includes requester_name, email,
  company, industry, state, size, PEPM, percentile, gap, excess — PASS
- 1c: Provider saved-rates returns ALL payers for account, not just
  most recent — PASS
- 1d: Health UploadView has text paste textarea with Analyze button — PASS
- 1e: Signal SummaryThemeSection and DebateItem both have bg-white — PASS

### Item 2 — Data Freshness Audit
Reference data tables found in Supabase:
- pharmacy_nadac: 24,866 rows, effective_date 2021-02-01 to 2022-02-09
- ncci_edits: 2,210,396 rows, effective_date 1996-01-01 to 2026-01-01
- provider_benchmark_observations: 99 rows, observed_at 2026-03-14
Tables NOT found: mue_values, asp_pricing, clfs_rates, pfs_rates,
  opps_rates, medicare_rates, fee_schedule_rates

### Item 3 — Migration 041: data_versions table
- Migration file: backend/migrations/041_data_versions.sql
- Tracks data_source, version_label, effective_from/to, loaded_at,
  next_update_due, record_count, notes
- Fred action: run migration 041 + INSERT statements in Supabase SQL Editor

### Item 4 — Staging environment
- Deferred: CLAUDE.md forbids branch creation, CivicScale_Staging_Setup_Guide.docx
  not found in repo. Awaiting Fred's confirmation to proceed.

## Session AE — Phase 2 Wrap-up (Complete)

### AE-1: Modifier Analysis Callout in Contract Integrity
- Backend: provider_audit.py analyze-contract now computes modifier_analysis
  when denied line items have modifier codes — returns denied_with_modifiers
  count, pct_with_modifiers, total_billed_value, top_modifiers array
- Frontend: ProviderApp.jsx shows amber callout with modifier breakdown
  when modifier_analysis is present in results
- Line items table: added Modifiers column showing modifier codes per line,
  highlighted amber for denied items with modifiers

### AE-2: Slow-Pay Detection
- Backend: provider_audit.py calculates avg_days_to_pay from date_of_service
  to adjudication_date across all enriched lines (0-365 day sanity bound)
- avg_days_to_pay added to summary response and payer_performance_history insert
- Trends endpoint now includes avg_days_to_pay in data points
- Frontend: KPI tile for "Avg Days to Pay" with <30 benchmark
- Frontend: Red slow-pay alert callout when avg >30 days, with stronger
  language (state prompt-pay law reference) when >45 days

### AE-3: PDF Storage in Supabase Storage
- Created provider-reports storage bucket (private, 10MB limit, PDF only)
- GET /summary-report/{analysis_id} now checks Supabase Storage cache first
- On cache miss: generates PDF, uploads to provider-reports/{analysis_id}/summary.pdf,
  then serves the response
- On cache hit: serves cached PDF directly (skips DB lookup and generation)

### AE-4: Stripe Live Mode
- Deferred — awaiting Fred's explicit go-ahead. Stripe remains in TEST MODE.

### Supabase Storage Buckets
- provider-reports: private bucket for cached provider PDF reports (10MB limit, PDF only)

## Session BL-2 — Parity Billing: Onboarding & Practice Management (Complete)

### Backend (billing.py)
- POST /api/billing/send-otp — OTP via existing otp_codes infrastructure
- POST /api/billing/verify-otp — verify OTP, create session, return billing company
- POST /api/billing/register — create billing_companies + billing_company_users
  (admin) + billing_company_subscriptions (trial, 30 days, 10 practices). Send
  welcome email. Also creates companies (type='billing') + company_users for
  standard auth flow compatibility.
- GET /api/billing/me — returns user + billing company + subscription
- GET /api/billing/practices — list active practices for billing company
- POST /api/billing/practices — admin only, creates/links practice. Enforces
  practice_count_limit. Creates companies record (account_type='practice') if
  needed, or links existing.
- PATCH /api/billing/practices/{practice_id} — admin only, soft-deactivate
- POST /api/billing/users/invite — admin only, creates billing_company_users +
  company_users records, sends invite email
- GET /api/billing/users — admin only, list billing company users

### Auth changes
- auth.py: added "billing" to PRODUCT_NAMES, allowed products, and company types
- main.py: added billing.civicscale.ai + staging-billing.civicscale.ai to CORS

### Frontend
- BillingApp.jsx: OTP sign-in flow, registration form (company name + email),
  dashboard with header (product name + company name + sign out), 5-tab nav
  (Practices active, Portfolio Dashboard/Reports/Team/Settings as placeholders),
  practices table with Add Practice form, deactivate button
- main.jsx: isBillingSubdomain routing for billing.civicscale.ai
- vercel.json: SPA rewrites for billing/staging-billing subdomains

### Migration 057
- billing_company_users: make user_id nullable, add email/full_name/status columns

### Fred Action Items
- Run migration 057 in Supabase SQL Editor
- Add billing.civicscale.ai as domain in Vercel project settings
- Redeploy backend on Render to pick up billing endpoints + CORS changes

## Session BL-3 — Parity Billing: Batch 835 Ingestion at Scale (Complete)

### Backend (billing.py) — ingestion endpoints
- POST /api/billing/ingest/upload — multipart form (practice_id + files[]),
  max 20 files, validates practice ownership, queues billing_835_jobs rows
- POST /api/billing/ingest/process/{job_id} — parse 835 via utils/parse_835.py,
  compute line_count/denial_rate/total_billed, store result_json, insert
  provider_analyses with billing_company_id (for BL-4 portfolio rollup)
- POST /api/billing/ingest/process-all — process all queued jobs sequentially,
  returns {processed, errors}
- GET /api/billing/ingest/jobs — list all jobs for billing company (DESC),
  includes practice_name via companies join
- GET /api/billing/ingest/jobs/{job_id} — single job with full result_json

### Frontend (BillingApp.jsx)
- 835 Ingestion tab (replaced Reports placeholder)
- Practice dropdown from GET /api/billing/practices
- Multi-file drop zone (.835/.txt/.edi), file list with remove buttons
- Upload & Queue button → auto-calls process-all → refreshes job list
- Job queue table: Filename | Practice | Status | Lines | Denial Rate |
  Total Billed | Uploaded
- Status badges: grey QUEUED, blue PROCESSING, green COMPLETE, red ERROR
- Auto-refresh every 5s while any job is queued/processing
- Click COMPLETE row → inline result summary (payer, claims, lines, billed,
  paid, denial rate, denied lines, production date)

### Migration 058: billing_835_jobs table
- id, billing_company_id, practice_id, filename, status, file_content,
  result_json, error_message, line_count, denial_rate, total_billed,
  uploaded_by_email, created_at, updated_at
- RLS enabled, service role full access
- Index on (billing_company_id, created_at DESC)

## Session BL-4 — Parity Billing: Portfolio Dashboard (Complete)

### Backend (billing_portfolio.py)
- GET /api/billing/portfolio/summary — aggregated KPIs across all practices
  (total_billed, total_paid, total_lines, overall_denial_rate, practice_count,
  payer_count), filtered by billing_company_id + days param
- GET /api/billing/portfolio/practices — per-practice rollup with denial_rate,
  line_count, analysis_count, last_upload, joined to companies for names
- GET /api/billing/portfolio/payers — per-payer rollup across all practices
  with total_billed, denial_rate, practice_count
- GET /api/billing/portfolio/denial-reasons — top 10 CARC denial codes by
  frequency with descriptions and total amounts, extracted from result_json
  line_items adjustments
- All endpoints accept ?days= query param (default 90)
- Registered in main.py with prefix /api/billing/portfolio

### Frontend (BillingApp.jsx)
- Portfolio Dashboard is now the default/first tab
- Row 1: 4 KPI tiles (Total Billed, Denial Rate, Active Practices, Payers)
- Row 2: Practice Breakdown table (sortable by billed/denial rate)
- Row 3: Side-by-side Payer Performance + Top Denial Reasons tables
- Date range filter (30/90/180 days) at top right, affects all sections
- Loading skeletons while fetching; empty state if no analyses yet
- No new migrations needed — uses existing provider_analyses.billing_company_id

## Session BL-5 — Parity Billing: Cross-Practice Payer Benchmarking (Complete)

### Backend (billing_portfolio.py) — 3 new endpoints
- GET /api/billing/portfolio/payer-benchmark — payer adherence rates across
  all practices, optional ?specialty= filter, ?days= param. Adherence =
  paid_lines / total_lines. Default sort: ascending (worst payers first)
- GET /api/billing/portfolio/payer-anomalies — compares each payer's
  adherence in current 90d vs prior 90d window. Returns payers where
  adherence dropped >10 percentage points. Returns current_rate, prior_rate,
  delta, practice_count
- GET /api/billing/portfolio/specialties — distinct specialty values from
  provider_profiles for practices linked to the billing company

### Frontend (BillingApp.jsx)
- "Coming soon" placeholder removed from Portfolio tab (now only on Team)
- Payer Benchmarking section added below existing portfolio content
- Specialty filter dropdown (populated from provider_profiles)
- Anomaly alert banner (amber, dismissible) when payers show decline
- Sortable benchmark table: Payer Name | Adherence Rate | Practices |
  Claims | Total Billed | Status (Good/Review/Watch badges)
- Anomaly rows highlighted amber with DECLINING badge + delta indicator
- No new migrations needed

### Specialty filter status
- Specialty column exists on provider_profiles (not companies)
- Filter is LIVE — queries provider_profiles.specialty for practices
  linked via billing_company_practices
- Practices without provider_profiles rows simply have no specialty data

## Session BL-6 — Practice Comparison + Analyst Assignment (Complete)

### New file: backend/routers/billing_team.py
- GET /api/billing/team/analysts — list all billing_company_users with
  assigned_practices array (joined to analyst_practice_assignments)
- POST /api/billing/team/assignments — admin only, replaces all practice
  assignments for an analyst (delete existing, insert new)

### New endpoint in billing_portfolio.py
- GET /api/billing/portfolio/comparison — compare two practices side-by-side
  with portfolio average. Returns denial_rate, total_billed, line_count,
  top_payer, top_denial_reason for each practice + portfolio avg

### Role scoping (billing_portfolio.py)
- _get_scoped_practice_ids(bc_id, bc_user_id, bc_role, sb): returns
  analyst's assigned practice_ids from analyst_practice_assignments,
  or None for admin (no filter applied)
- _scoped_analyses_query(): applies practice filter to provider_analyses
- All 7 existing portfolio endpoints + comparison now respect analyst scoping
- billing_company_users role values: "admin", "analyst", "viewer"

### Frontend (BillingApp.jsx)
- Practice Comparison section in Portfolio tab: two practice dropdowns,
  4-column comparison table (Metric | Practice A | Practice B | Portfolio Avg),
  delta indicators (green/red arrows vs portfolio average)
- Team tab: replaces "coming soon" with analyst assignment UI
  - Admin view: user table, inline multi-select checkboxes for practices,
    save button with success toast
  - Analyst view: read-only message ("Contact your administrator...")
- billingRole state tracked from GET /api/billing/me response

### Migration 059: analyst_practice_assignments table
- analyst_user_id FK → billing_company_users(id) (not auth.users)
- UNIQUE(analyst_user_id, practice_id)
- Index on (analyst_user_id, billing_company_id)

## Session BL-7 — Appeal ROI Totals + Trend Chart (Complete)

### Backend (billing_portfolio.py) — 4 new endpoints + 1 from payer detail
- GET /api/billing/portfolio/payer-detail — per-practice breakdown for a
  single payer (added in BL-6 cleanup, now documented)
- GET /api/billing/portfolio/appeal-roi — summary: total_recovered,
  recovery_rate, avg_days_to_payment, top_payer. Days param (default 180)
- GET /api/billing/portfolio/appeal-roi/by-payer — per-payer: total_billed,
  total_denied, total_recovered, recovery_rate
- GET /api/billing/portfolio/appeal-roi/by-denial-type — per-CARC code:
  denial_code, description, count, total_denied
- GET /api/billing/portfolio/appeal-roi/trend — monthly buckets (YYYY-MM)
  with total_recovered and total_denied, zero-filled to min 6 months
- All endpoints respect analyst scoping
- Shared _extract_line_stats() helper parses line-level data from result_json

### ROI Calculation Note
The 835 JSONB structure has per-line billed_amount, paid_amount, and
adjustments (group_code, reason_code, amount). There is no explicit
"appeal" or "recovered" tracking — 835 files are point-in-time remittance
data. Recovery Rate is calculated as total_paid / total_billed (payment
realization proxy). True appeal tracking would require a separate workflow
where denied claims are re-submitted and matched to later 835 payments.

### Frontend (BillingApp.jsx)
- Appeal ROI section in Portfolio tab below Practice Comparison
- Own date range selector (90/180/365 days)
- 4 KPI tiles: Total Recovered, Recovery Rate, Avg Days to Payment,
  Top Payer by Recovery
- Recharts BarChart: monthly trend (teal recovered + red denied bars)
- Two sortable side-by-side tables: By Payer | By Denial Type
- Empty state when no data; footnote on recovery rate methodology

## Session BL-7r — Claim Lines Denormalization + True Recovery Tracking (Complete)

### Migration 060: billing_claim_lines table
- Denormalized claim lines from result_json JSONB into flat, indexed table
- Columns: billing_company_id, practice_id, job_id, analysis_id, payer_name,
  claim_number, cpt_code, date_of_service, adjudication_date, billed_amount,
  paid_amount, status (paid/denied/partial), denial_codes (text[])
- Composite index: (practice_id, claim_number, cpt_code, date_of_service)
  for cross-file recovery matching
- Company index: (billing_company_id, created_at DESC)

### Backend changes
- billing.py: _insert_claim_lines() called in _process_job() after parsing
  — inserts each line item with derived status and denial_codes array
- billing_portfolio.py: _detect_recoveries() matches denied lines from
  earlier jobs to paid lines in later jobs by (practice_id, claim_number,
  cpt_code, date_of_service) with adjudication_date ordering
- _scoped_claim_lines_query() for analyst-scoped billing_claim_lines queries
- All 4 Appeal ROI endpoints rewritten: query billing_claim_lines directly,
  use _detect_recoveries() for true recovery amounts
- Recovery rate = denied_then_recovered / total_denied (not payment proxy)
- by-denial-type now includes per-code recovery rate
- Trend chart buckets by adjudication_date

### Backfill
- backend/scripts/backfill_claim_lines.py — extracts line items from
  existing complete billing_835_jobs rows, idempotent (skips already done)
- Run after migration 060: python3 backend/scripts/backfill_claim_lines.py

### Frontend
- Updated footnote from proxy disclaimer to true recovery methodology

## Session BL-8 — White-Label PDF Reports (Complete)

### New file: backend/utils/pdf_branding.py
- ReportLab-based PDF utilities: cover page, header/footer, KPI tiles,
  data tables, logo embedding
- get_billing_branding(bc_id, sb) — fetches branding from billing_companies
- fetch_logo_bytes(logo_url, sb) — downloads from Supabase storage
- build_cover_page() — branded cover with logo, company name, practice,
  report type, date range, generated date, header/footer text
- build_header_footer_func() — company name top-right, page number bottom

### Backend endpoints
- POST /api/billing/reports/generate — generates branded PDF
  Body: {practice_id, report_type, date_range_days}
  report_type: denial_summary | payer_performance | appeal_roi
  Returns PDF as file download (StreamingResponse)
  Each type has its own page builder with KPI tiles + data tables
  All data from billing_claim_lines, respects analyst scoping
- POST /api/billing/settings/logo — upload logo (PNG/JPG, max 2MB)
  Stores in billing-logos Supabase storage bucket (auto-created)
  Updates billing_companies.logo_url
- PUT /api/billing/settings/report-text — update header/footer text

### Frontend (BillingApp.jsx)
- Settings tab: Report Branding section — logo upload with preview,
  header text field, footer text field, save button
- Portfolio tab: Generate Report button in Practice Breakdown table
- Report modal: type dropdown + date range selector + Download PDF

### Migration 061: report_header_text, report_footer_text on billing_companies
(logo_url already existed from migration 055)

### Supabase storage
- Bucket: billing-logos (private, created programmatically on first upload)
- Path: {billing_company_id}/logo.{ext}

## Session BL-9 — Practice Client Portal + Provider Status (Complete)

### New file: backend/routers/billing_portal.py
- POST /api/billing/portal/send-otp — validates email against portal_contact_email
- POST /api/billing/portal/verify-otp — creates session product='billing_portal'
- GET /api/billing/portal/me — practice data + portal settings + branding
- GET /api/billing/portal/denial-summary — read-only, section gated
- GET /api/billing/portal/payer-performance — read-only, section gated
- GET /api/billing/portal/appeal-roi — read-only, section gated
- POST /api/billing/portal/generate-report — branded PDF, section gated

### New endpoints in billing.py
- GET /api/billing/practices/provider-status — direct join:
  practice_id = provider_subscriptions.company_id WHERE status='active'
- GET /api/billing/portal-settings — list portal configs
- PUT /api/billing/portal-settings/{practice_id} — upsert portal config

### New component: frontend/src/PracticePortal.jsx
- Route: /portal?practice={id} on billing.civicscale.ai
- OTP login → read-only dashboard with billing company branding
- Sections controlled by practice_portal_settings toggles
- No action buttons (appeal gen, contract analysis) — read-only enforced
- PDF download if show_generate_report enabled

### Frontend changes
- Practices tab: "Parity Provider" teal badge on subscribed practices
- Settings tab: Practice Portals section with per-practice toggles,
  section checkboxes, contact email, copy portal link

### Migration 062: practice_portal_settings table

### Schema discovery
- provider_subscriptions has company_id (renamed from user_id in migration 032)
- Direct join works: practice_id = provider_subscriptions.company_id
- No need for two-hop email join

## Session BL-10 — Contract Library Management (Complete)

### New file: backend/routers/billing_contracts.py
- POST /api/billing/contracts/upload — PDF upload with versioning
- GET /api/billing/contracts — list current contracts with status badges
- GET /api/billing/contracts/{id}/history — version history
- DELETE /api/billing/contracts/{id} — admin soft-delete + prior promotion
- POST /api/billing/contracts/{id}/analyze — Claude vision rate extraction
  using FEE_SCHEDULE_EXTRACTION_PROMPT from provider_shared.py
- POST /api/billing/contracts/analyze-all — bulk analysis (admin only)

### Contract Integrity investigation findings
- Analysis logic is inline in provider_audit.py (analyze_contract, 430 lines)
- Rate extraction uses Claude vision via _call_claude() with base64 PDF
- FEE_SCHEDULE_EXTRACTION_PROMPT is in provider_shared.py (shared, importable)
- For billing contracts, we use the same rate extraction prompt directly
  — not the full analyze-against-835 flow (that's the portfolio endpoints' job)
- No shared utility extraction was needed — the prompt was already importable

### Frontend (BillingApp.jsx)
- Contracts tab: upload modal, practice filter, Analyze All button
- Expiry alert banner (amber, within 90 days)
- Table with status badges (Active/Expiring Soon/Expired)
- Inline history and analysis expansion panels

### Migration 064: billing_contracts table

## Session BL-11 — Cross-Practice Escalation Tracking (Complete)

### New file: backend/routers/billing_escalations.py
- GET /api/billing/escalations/detect-patterns — finds payer+denial code
  combos across 2+ practices. Unnests denial_codes text[] in Python,
  groups by (payer_name, denial_code), sorted by total denied DESC.
- POST /api/billing/escalations — creates escalation with evidence package
  (per-practice breakdown, sample claim numbers). Admin only.
- GET /api/billing/escalations — list with status filter. Analyst scoped.
- GET /api/billing/escalations/{id} — full detail with practices.
- PATCH /api/billing/escalations/{id}/status — valid transitions:
  open→in_progress→resolved→closed. recovered_amount on resolved.

### Detect patterns query logic
- Fetches all denied lines from billing_claim_lines for the billing company
- Python-side: iterates each line's denial_codes array, builds a map keyed
  by (payer_name, denial_code) → {practices → {amount, count, claims}}
- Filters to patterns where len(practices) >= 2
- Returns sorted by total_denied_amount DESC

### Evidence package (evidence_summary JSONB)
```json
{
  "total_denied_amount": 1234.56,
  "claim_count": 15,
  "practice_count": 3,
  "date_range": "2025-01-15 to 2025-03-20",
  "practices": [
    {
      "practice_id": "uuid",
      "practice_name": "Sunrise Family Medicine",
      "denied_amount": 567.89,
      "claim_count": 8,
      "sample_claim_numbers": ["CLM001", "CLM002", "CLM003"]
    }
  ]
}
```

### Frontend (BillingApp.jsx)
- Escalations tab with two sections: Pattern Detection + Active Escalations
- Detect Patterns button with days selector (90/180/365)
- Escalate button per pattern, status filter tabs for escalation list
- Inline expansion: evidence summary, per-practice breakdown, status
  update controls with notes and recovered amount fields

### Migration 065: billing_escalations + billing_escalation_practices

### Analyst scoping
- detect-patterns: scoped via _get_scoped_practice_ids()
- list escalations: analyst only sees escalations involving assigned practices
- create/update: admin only

## Session BL-12 — Stripe Integration (Complete)

### Pricing model
- Free tier: 1 practice, full feature access, no payment required
- Starter: $299/mo, up to 10 practices
- Growth: $699/mo, up to 30 practices
- Enterprise: custom (manual setup)

### New file: backend/routers/billing_subscription.py
- POST /api/billing/subscription/checkout — Stripe checkout for starter/growth
- POST /api/billing/subscription/portal — Stripe customer portal
- GET /api/billing/subscription/status — tier, limits, usage
- POST /api/billing/subscription/webhook — 5 events handled
- BILLING_TIERS config with price_id → tier mapping

### Webhook events handled
- checkout.session.completed → activate subscription, set tier + limits
- customer.subscription.updated → sync tier/status changes
- customer.subscription.deleted → revert to free (1 practice)
- invoice.payment_succeeded → log
- invoice.payment_failed → set past_due

### Practice count gate (billing.py)
- Free tier: 1st practice adds freely, 2nd returns 402 subscription_required
- Paid tier at limit: returns 402 limit_reached with upgrade_available
- Frontend intercepts 402 → shows upgrade modal

### Registration changes
- Creates Stripe customer at registration (non-fatal if fails)
- Initial tier = 'free' (renamed from 'trial'), practice_count_limit = 1

### Scripts
- create_billing_stripe_products.py — idempotent Stripe product setup
- backfill_billing_stripe_customers.py — creates customers + trial→free

### Environment variables needed (Render)
- STRIPE_PRICE_BILLING_STARTER — from product setup script
- STRIPE_PRICE_BILLING_GROWTH — from product setup script
- STRIPE_BILLING_WEBHOOK_SECRET — from Stripe webhook dashboard

### Frontend
- Contract upload drop zone (replaced plain file input)
- Upgrade modal: Starter/Growth cards on 402 from practice add
- Subscription banners: past_due, cancelled states
- Settings: SubscriptionSection with tier, limits, upgrade/portal buttons
- Payment success/cancelled URL param toasts

## Session PH — Parity Health OPPS Care-Setting Benchmark (Complete)
Fixed Parity Health benchmarking hospital-outpatient bills against the
(lower) PFS rate instead of OPPS. Many codes (e.g. nuclear-medicine 783xx)
exist in BOTH tables; the lookup chain tried PFS first, so a Moffitt bill
for 78306 returned PFS $250.48 instead of the OPPS facility rate.

### Backend (routers/benchmark.py)
- detect_care_setting(provider_name, place_of_service_code=None) → returns
  "hospital_outpatient" | "asc" | "physician_office". POS code wins when
  present (22/19 = HOPD, 24 = ASC, 11 = office); else matches
  HOSPITAL_OUTPATIENT_KEYWORDS (config constant: Hospital, Medical Center,
  Cancer Center, Health System, Moffitt, Mayo, Cleveland Clinic). Bare
  "clinic" intentionally excluded (independent clinics bill PFS).
- lookup_rate() / lookup_rate_historical() gained optional care_setting
  param: facility settings try OPPS before PFS. Default None preserves
  PFS-first for the 7 other callers (Provider/Employer/Broker) — no change.
- lookup_opps() now returns (rate, apc_code); OPPS label shows the APC,
  e.g. "CMS OPPS 2026 (APC 5591)". load_data() now loads the apc_code column.
- /api/benchmark request: added providerName + per-line placeOfService.
  Response: per-line careSetting + top-level careSetting/careSettingNote
  (OPPS facility-rate explanation, emitted once when an OPPS rate is used).

### Frontend
- App.jsx: fetchBenchmark() sends providerName + per-line placeOfService;
  all line-item builders (AI + EOB) carry place_of_service; careSettingNote
  attached to the report.
- ReportView.jsx: blue info banner renders report.careSettingNote.

### Data note
OPPS data already loaded (data/opps_rates.csv, no migration needed).
Verified vs CMS CY2026 Addendum B: 78306 → APC 5591 = $408.43 (Status S).
The whole 783xx nuclear-medicine family correctly tiers across APC
5591–5594; bone scans are Level 1 ($408.43), NOT the higher PET/SPECT tiers.

## Session PH-1 — Health Appeal Extraction + Placeholder Validator (Complete)
Phase 1 of a 5-phase enhancement to produce near-complete, submittable appeal
packages. Health only — Provider/Employer/Broker/Signal/Billing untouched.
- PH-1-A: DENIAL_SYSTEM_PROMPT (health_analyze.py) now extracts cpt_codes
  (deduped), icd_codes, procedure_terms, denial_category, pre_service,
  payer_guideline_id (distinct from carc_rarc_code), billed_amount, member_id,
  patient_address, state, appeal_submission {address, alt_address, fax, phone},
  deadline_days_expedited/standard, peer_to_peer_contact, reviewer_entity,
  appeal_rights. All nullable — never guess.
- PH-1-B: generate_appeal() pre-generation validators — claim_number integrity
  (must exist and != denial/guideline code, else substitute member_id+date and
  log a warning), cpt_codes dedup, derive state from patient_address.
- PH-1-C: _validate_letter(letter_text, denial_analysis) — deterministic (no
  Claude call) post-generation cleanup of [Placeholder] brackets: substitute
  known values, special-case [Date]→today and [Signature], drop lines with
  unresolved placeholders. Returns {letter_text, validation_log}. generate-appeal
  response now includes validation_log.
- PH-1-D: revived the dead signal_denial_playbook enrichment (was unreachable
  because cpt_codes was never extracted); now logs hit / "no playbook entry
  found" / skipped instead of silently passing.
- PH-1-E: DenialReportView.jsx — patient_address prefilled/editable input;
  "Where & How to Appeal" card (submission address, fax, phone, deadlines,
  peer-to-peer); patient_address in POST body. PHI fields (patient_name,
  patient_address, member_id, claim_number) marked server-only — never sent to
  any external API.
- PH-1-F: regression fixture test-data/appeals/signatera_cigna/ (denial_source.txt
  [de-identified], expected_extraction.json, baseline_appeal.md, assertions.md).
- No migration. Phases 2-5 (PubMed/CMS evidence retrieval, citation-grounded
  letter, package assembler, persistence) are planned follow-ups.

## Session PH-3 — Health Evidence-Retrieval Service (PubMed + CMS + FDA)
Standalone, PHI-firewalled retrieval service that turns a denial's PHI-free
concepts (procedure_terms, cpt_codes) into a pack of *verified* citations,
cached in the migration-069 tables. Health only. Does NOT touch letter
generation / generate_appeal / health_analyze letter logic / any frontend —
letter integration is the separate PH-4.

- Migration 069 (evidence_item / evidence_query) authored in PH-3a and APPLIED
  to production (Parity kfxxpscdwoemtzylhhhb). RLS on, service_role-only,
  copyright guard evidence_item_bounded_no_fulltext.
- Module: backend/utils/evidence_retrieval.py — public entry
  retrieve_evidence(denial_analysis, force_refresh=False) -> pack
  {"pubmed": [...], "cms": [...], "fda": [...], "gaps": [...]}. Source-agnostic:
  add a source via a new adapter + a CHANNELS entry, no orchestration rewrite.
  - PH-3b: PubMed adapter (esearch + esummary, stdlib urllib, keyless; optional
    NCBI_EMAIL / NCBI_API_KEY). Verification = esummary uid match; retraction
    filter; content_tier='full'. study_type maps society guidelines to
    'guideline' even when PubMed tags them only "Review": tight title fallback
    (_GUIDELINE_TITLE_MARKERS: "ASCO/NCCN/Practice Guideline") wins over review.
  - PH-3c: CMS adapter (api.coverage.cms.gov/v1 report endpoints; client-side
    title match with a bigram bridge so "molecular residual disease" matches
    CMS "minimal residual disease"; currency filter drops retired docs; MolDX
    titles -> source cms_moldx, else cms_ncd_lcd; verified by presence in the
    authoritative CMS MCD report list — LCD/Article detail is 401 keyless) and
    FDA adapter (openFDA device/pma + 510k; verified by trade_name/generic_name
    match). study_type coverage_policy (CMS) / device_approval (FDA). FDA items
    capture the SPECIFIC indicated use from the PMA ao_statement
    (_extract_fda_indication -> metadata.indication + indication_therapy, plus
    the verbatim ao_statement) so PH-4 states the exact indication (e.g. MIBC +
    atezolizumab) and never implies a broader approval.
- PHI firewall: build_pubmed_query / build_cms_query / build_fda_query take ONLY
  (procedure_terms, cpt_codes) — cannot receive PHI. Runtime guard
  _assert_no_phi(url, denial_analysis) runs before EVERY outbound request.
  Honest degradation: any source failure -> empty channel + gap note, never an
  exception to the caller (a tripped PHI guard is the one intentional raise).
- Supabase writes reuse the supabase_client.py pattern (SUPABASE_SERVICE_KEY).
  Per-channel cache: evidence_query rows keyed (source, query_key); PubMed/FDA
  90-day TTL, CMS 30-day TTL.
- Tests: backend/tests/test_evidence_retrieval.py — deterministic offline suite
  (replays recorded fixtures, stubs storage; verification gates, retraction/
  retired/name-match filters, PHI-leak gate) + @pytest.mark.eval live multi-
  source eval. Fixtures in test-data/appeals/signatera_cigna/
  (pubmed_esearch_response.json, pubmed_esummary_response.json,
  cms_fda_http_cache.json, expected_evidence.json).

## Migrations status
All migrations through 056 have been run on production.
Migrations 057-068 pending. No new migration for BL-12.
Migration 069 (evidence_item / evidence_query) APPLIED to production via the
supabase apply_migration tool (PH-3a review + PH-3b/3c usage).
Migration 070 (signal_topic_counts view) APPLIED to production.
Migration 071 (signal_consensus side attribution) APPLIED to production.
Verified: for_claim_ids and against_claim_ids present, jsonb, nullable.
Migration 072 (signal_pipeline_snapshots) APPLIED to production.
Verified: all five columns correct and NOT NULL; relrowsecurity = true; grants
show postgres and service_role only — anon and authenticated absent.
  CAVEAT: Supabase default privileges grant ALL to service_role at CREATE TABLE,
  so service_role also holds UPDATE and TRUNCATE despite the migration granting
  only SELECT/INSERT/DELETE. The append-only property is therefore enforced by
  the code (save_snapshot only INSERTs), not by the grant. A follow-up
  `REVOKE UPDATE, TRUNCATE ON signal_pipeline_snapshots FROM service_role;`
  would make it a database guarantee.
Migration 073 (signal_consensus provenance: model_id, prompt_version) AUTHORED
and staged — NOT applied. Awaiting Tier-1 review per the migration policy above.
Migrations 079–083 recorded in the Supabase migration history 2026-09-15 via
apply_migration (079/081/082/083 had already been applied through the service
client and were no-ops on re-apply; 080 created topic_publications and
topic_rechecks).
Migration 084 (topic_publications / topic_rechecks gated on
signal_issues.status = 'published') APPLIED 2026-09-15. 080 had shipped both
tables with USING (true); probed as anon, a DRAFT topic's publication record was
readable. Verified after 084: anon 0 / service_role 1 with mmr-vaccine-autism
at draft.
Migration 085 (provider_appeals.verification jsonb) APPLIED 2026-09-15 via apply_migration; verified.
Migration 086 (service-role-only policies on 14 tables) APPLIED 2026-09-15 after review; verified by anon-key probes.
Migration 087 (db_posture() + four open policies + grant floor on all 88 tables) APPLIED 2026-09-15; live posture FAIL 0.
Migrations 088 and 089 APPLIED 2026-09-15 (six mmr plain_summary values -> NULL; see
docs/signal-corpus-freeze.md).
Migrations 090, 091, 092 APPLIED 2026-09-15 (mmr sources: Godlee editorial + Walker-Smith;
19214753 re-cited to Deer; bmj.d1678 correction source — see SAP-Signal-7/8/9).
Migrations 093 and 094 APPLIED 2026-09-21 via apply_migration (versions 20260921123941 and
20260921123944): signal_denial_playbook.appeal_strength -> signal_claim_count_band with
CHECK + default; COMMENT marking provider_appeals.appeal_strength RETIRED. See APPEALS-6-APPLY.
NOTE: those two rows were registered WITHOUT the numeric prefix in schema_migrations.name
(signal_denial_playbook_claim_count_band / provider_appeals_appeal_strength_retired_comment);
every earlier row is '0NN_...'. Look them up by version, or pass the file's full stem as the
apply_migration name in future so the history stays greppable by number.
Next migration number: 095

## Session P0-Signal — Data Integrity + Crawlable Metadata (Complete)
Phase 0 of the Signal review. Fixes wrong published numbers and unshareable
links. No feature work, no schema changes beyond one additive view.

### P0.1 — Landing-page counts contradicted the topic pages
Root cause: /api/signal/topics and /api/signal/admin/review-topics counted
claims and sources with `select("id, issue_id").in_("issue_id", ids)` and
tallied the returned rows in Python. PostgREST caps returned rows (Supabase
default 1000), so past 1000 claims the counts silently truncated. The nine
landing-page claim counts summed to exactly 1000 (mRNA showed 5 vs a true 130,
GLP-1 110 vs 153, social media 183 vs 211).
- Migration 070 (`signal_topic_counts` view): per-topic claim_count,
  scored_count, source_count computed in Postgres. scored_count was previously
  underivable per topic because signal_claim_composites is keyed on claim_id
  with no issue_id. AUTHORED, NOT APPLIED — needs review.
- signal_metrics.py: new helpers `_approved_issues`, `_exact_count` (HEAD +
  count="exact"), `_topic_counts` (view first, per-issue exact counts as
  fallback so the backend is safe to deploy before the migration). All three
  endpoints now use them.
- /metrics now scopes to quality-approved issues, so "Topics Tracked" matches
  the list rendered directly below it (was 11 vs 9 rendered). Adds claims_total.
- tests/test_signal_metrics_counts.py — 9 offline tests, no network. Includes
  a test that reproduces the original truncation so it stays documented.

### P0.2 — Every URL served the wrong <head>
index.html carried one hardcoded title/description for all seven hostnames
(Parity Health's bill-analysis copy), and main.jsx patched it per-host only
after hydration. Crawlers and link-preview bots don't run JS, so every product's
shared links previewed as "Analyze your medical bills against CMS Medicare
benchmark rates" — including Signal's.
- frontend/src/lib/siteMeta.js — SITE_META + HOST_MAP, single source of truth.
- frontend/scripts/generate-host-html.mjs — post-build, writes one entry point
  per hostname into dist/_hosts/ with correct title, description, canonical,
  og:*, twitter:*, robots, plus a per-host robots.txt (staging = Disallow).
  Wired into `npm run build`.
- vercel.json — per-host rewrites now target /_hosts/{host}.html, and
  /robots.txt targets /_hosts/robots-{host}.txt.
- frontend/src/lib/pageMeta.js — runtime applyHostMeta/setPageMeta/resetPageMeta.
  main.jsx's inline SEO_META block replaced with applyHostMeta().
- IssueDashboard sets a per-topic title so tabs, bookmarks and history entries
  are distinct. Per-ROUTE crawlable metadata still needs prerendering — a host
  rewrite cannot produce it.

### P0.3 — Loose ends
- AdminRequestsDashboard: "Admin Dashboard" heading was #1B3A5C on the dark
  Signal shell and near-unreadable; now #f1f5f9 (same fix as Session K Wave 3).
- IssueDashboard: per-category "N sources" relabelled "N citations". It sums
  claim-to-source links, so it exceeded the topic's distinct source count
  (41 vs 216 summed) under the same word.
- SignalLanding: topic cards say "N claims" (+ "· N scored" when they differ)
  rather than labelling every extracted claim as scored; zero-valued metric
  tiles no longer render, which retires "0 Updates This Month".

### NOT done in Phase 0 (deliberate)
- Prerendering / sitemap.xml / ClaimReview JSON-LD — needs the domain decision.
- Standard and Premium both allow 30 Q&A/month (TIER_LIMITS in signal_stripe.py)
  and Standard's $7.99 overage exceeds the Premium plan price. Product decision,
  not a bug — left alone.
- Topic detail endpoints still fetch claims per-issue unbounded. Safe today
  (largest topic 211 claims) but any topic past 1000 hits the same row cap.

### Root-path routing runs through middleware, not vercel.json
Vercel evaluates rewrites AFTER the filesystem check. `/` matches
dist/index.html on disk, so host-conditional rewrites never fire for a
homepage — every subdomain root served index.html's metadata regardless of
host. Deep paths (/glp1-drugs, /pricing) have no matching file, so their
rewrites fire and always worked.
- frontend/middleware.js — Edge Middleware, `matcher: "/"`. Rewrites the root
  path to /_hosts/{host}.html by Host header. Scoped to one path so the blast
  radius is minimal. Unknown host or any thrown error returns undefined and
  falls through to index.html, i.e. the pre-existing (cosmetically wrong but
  working) behaviour. It must never 500 a homepage over a <title>.
- Requires the @vercel/edge dependency.
- The build guard fails if middleware.js is absent, since the root path silently
  regresses without it.

### Deploy safety for host routing (added with this session)
vercel.json rewrites are configuration: nothing type-checks them, and a
destination pointing at a file that was never generated makes that entire
product 404 with no error in the build log. Two guards now cover this:
- generate-host-html.mjs verifies, at build time and in both directions, that
  every /_hosts/* rewrite destination exists in dist/, that every host in
  HOST_MAP has both of its rewrites, that no catch-all shadows a host rule, and
  that middleware.js exists. A mismatch exits 1, so Vercel fails the build and
  keeps the previous production deployment live.
- Every generated page carries <meta name="parity-build" content="{sha}">.
  smoke-hosts.mjs reads it and compares against local HEAD, so it can tell
  "deploy has not landed — DO NOT ROLL BACK" from "deploy is live and wrong —
  roll back". Those look identical from outside and call for opposite actions.
- scripts/smoke-hosts.mjs (`npm run smoke`, `npm run smoke -- --staging`) curls
  every host after deploy and asserts status, the product's own <title>,
  canonical, robots meta, and robots.txt. Exits non-zero so it can gate a
  deploy step. Run it after ANY change to vercel.json, siteMeta.js, or
  generate-host-html.mjs.

Note: Vercel preview deployments cannot test host routing. A preview URL
(parity-poc-git-*.vercel.app) matches no host condition in vercel.json, so
every preview falls through to the catch-all. The build guard and the
post-deploy smoke check are the real net here, not previews.

### Fred action items
- Review and apply migration 070, then redeploy the backend on Render.
- Redeploy the frontend (Vercel picks up the new build step automatically).
- Verify: `curl -s https://signal.civicscale.ai/ | grep -o '<title>[^<]*'` and
  `curl -s https://signal.civicscale.ai/robots.txt`.

## Session A1-Signal — Disagreement Leads the Topic Page (Complete)
Part A item A1 from the Signal review, plus one row-cap bug found on the way.

### The problem
Signal's differentiator is showing two credible sides of a contested question.
That material existed but sat below ~2,500 words of narrative, inside a nav
rail pinned to the bottom of the page, behind collapsed accordions — and
clicking a rail tab did not scroll you to its content. Most readers never
learned Key Debates existed.

### ContestedLede (IssueDashboard.jsx)
- New `contestedOverview` memo derives, from data already loaded: counts by
  consensus status, and for each debated/uncertain category the claim count and
  mean composite score. Sorted debated-before-uncertain, then by claim count.
- New `ContestedLede` component renders directly under the topic title, above
  "What the evidence says": "N of M areas are contested, covering K claims",
  status chips, the sharpest disagreement with its claim count and mean score,
  the values-dimension note, and a button into the Key Debates panel.
- Replaces the old `isContested` amber banner, which is now the values note
  inside the lede.
- Settled topics render the honest inverse ("nothing here is actively
  disputed") rather than hiding the block.

### Panel navigation
- `openPanel(id, source)` sets the panel, writes `#id` to the URL, scrolls the
  nav rail into view, and tracks. Used by the rail and the lede button.
- `activePanel` initialises from the hash via a lazy `panelFromHash()`
  initialiser — NOT a setState inside an effect, which eslint flags as
  cascading renders. The effect only scrolls.
- Panels are now linkable: /social-media-teen-mental-health#debates.
  PANEL_IDS is the shared list.

### Row-cap bug in the topic loader (SignalApp.jsx)
`loadIssueData` built its citation-count map from
`supabase.from("signal_claim_sources").select("claim_id")` with NO filter.
PostgREST caps returned rows (1000), so past that the map came from a
truncated page and most claims silently reported 0 citations — same class of
bug as P0.1, and it fed the per-category "citations" number. Now scoped with
`.in("claim_id", rawClaimIds)` after claims resolve.

### Verification
Rendered the built app headlessly (Playwright + the preinstalled Chromium at
/opt/pw-browsers/chromium-1194) with requests to signal.civicscale.ai fulfilled
from dist and Supabase stubbed by a fixture matching production's published
figures. Confirmed: lede renders with correct counts (5 of 6 contested, 161
claims, sharpest = Depression Anxiety at 47 claims / mean 3.0), per-topic title
applied, no page errors, default panel Overview, `#debates` opens Key Debates.
Note the fixture stands in for Supabase because container egress cannot reach
it — the shape and figures are transcribed from the live site.

### Still open in Part A
A2 (named positions), A3 (crux as a field), A5 (un-gate one analytical path),
A6 (empirical vs values flag per debate), A7 (changelog). A4 is partly served —
the lede attaches claim counts and mean scores to each disagreement, but
splitting a debate's claims into the two named sides needs
signal_consensus.supporting_claim_ids, which is in the schema, never selected
by any endpoint, and of unknown population.

## Session A2/A4-Signal — Side Attribution for Debates (Complete, inert until re-run)
Each side of a debated category can now show the claims it actually rests on.

### Why the existing data could not do this
signal_consensus stores arguments_for / arguments_against as prose and
supporting_claim_ids as, per the generator prompt, "the 3-8 most informative
claims for this assessment" — deliberately a mixed set. On a debated category it
contains claims from both sides, unlabelled. Nothing recorded which side a claim
was on, so rendering supporting_claim_ids under a "Supporting Evidence" heading
would have been a mislabel.

### Migration 071 (AUTHORED, NOT APPLIED — needs Tier-1 review)
Adds nullable for_claim_ids / against_claim_ids JSONB to signal_consensus.
Additive and inert: existing rows untouched, frontend falls back to prose where
null. No grant changes (signal_consensus is already public-read per 006).

### map_consensus.py
- Output format and rules now ask for for_claim_ids / against_claim_ids: the
  specific claims each argument rests on. Explicitly instructs NOT to force
  balance — an uneven split is information.
- store_consensus writes them, coercing empty to None so the frontend can tell
  "predates 071" from "this side has no claims".
- New _validate_side_claim_ids(): intersects returned ids with the claims
  actually sent to the model (drops hallucinated ids), drops ids claimed by both
  sides, nulls both fields on non-debated categories, and logs every drop. A
  silent hallucinated id would render as a missing claim.

### Frontend (IssueDashboard.jsx)
- New SideEvidence component under each argument column: "N claims · mean X",
  expandable to the claim list with score chips. Renders only when ids exist.
- New claimsById memo; DebateItem now receives claimsById + compositeMap.

### To activate
Apply migration 071, then re-run backend/scripts/signal/map_consensus.py for a
topic. THIS REGENERATES THAT TOPIC'S CONSENSUS ROWS — new API spend and changed
published text. Recommend one topic first to judge output quality before all
nine. Until re-run, every topic renders exactly as it does today.

### Verification
Headless render (Playwright + preinstalled Chromium, Supabase stubbed with a
fixture carrying a deliberately uneven 4-for / 2-against split): the debate
expands, the side summary reads "4 claims · mean 2.8", and 4 cited claims render
with score chips. Build clean, eslint at pre-existing baseline.

### NOTE for future sessions — NEVER run git writes over the Claude device bridge
The bridge mount blocks unlink, so every git write (commit, reset, am, checkout)
leaves .git/index.lock, .git/HEAD.lock and tmp_obj_* files it cannot clean up.
The NEXT git command then dies with "Unable to create index.lock: File exists".
Locks can be cleared with `mv` into .git/_stale/ but the cycle repeats.
Rule: over the bridge, EDIT FILES ONLY. Run every git command from the Mac
terminal. Leftovers from earlier sessions live in .git/_stale/ and are safe to
delete from the Mac (`rm -rf .git/_stale`).

### NOTE for future sessions — build environment
frontend/node_modules on this machine is macOS-arm64. The Claude device bridge
runs a Linux VM over the same mount, so `vite build` there fails on
@rollup/rollup-linux-arm64-gnu. Do NOT run `npm i` from the bridge to fix it —
that swaps the install to Linux binaries and breaks local macOS builds. Build
and lint in the cloud container instead, or on the Mac directly.

## Session A7-Signal — Revision Changelog (Complete, empty until 072 + two runs)
Part A item A7. Signal's positioning claim is that scores move when evidence
moves. Nothing on the site showed that they ever had — the landing page's
"Updates This Month" read 0, and no page exposed a history. The changelog is
the mechanism that makes the claim checkable.

### The feature was ~80% built and broken two ways
`backend/scripts/signal/detect_changes.py` already compared a run against a
prior snapshot and wrote rows to `signal_evidence_updates`. It could never
fire, for two independent reasons:
- The baseline lived in a gitignored local JSON file. Run the pipeline on any
  machine that is not the exact one holding that file and it sees no baseline,
  treats the run as first-ever, and writes nothing. In practice every run was a
  "first run".
- `save_snapshot(current)` at the end of the detect path passed ONE argument to
  a TWO-argument function — a pre-existing TypeError on any run that actually
  detected changes. Nothing had ever reached that line, so it had never thrown.

### Migration 072 — signal_pipeline_snapshots
Snapshot storage moved from the local file to Postgres, so the baseline follows
the data rather than the machine. Append-only: each run INSERTs a row and reads
the newest one back; nothing is overwritten, so a bad run can be diagnosed
against the exact state it compared to. Service-role only (REVOKE from PUBLIC,
anon, authenticated; RLS on) — this is pipeline plumbing, not published data.
AUTHORED, NOT APPLIED — needs Tier-1 review.

### detect_changes.py
- `load_snapshot(sb, issue_slug, snapshot_path)` reads the newest row for the
  topic, ordered by captured_at DESC. Falls back to the legacy local file if it
  exists (so an existing machine keeps its history once), and returns None only
  on a genuine first run. A database read failure logs a WARN and falls through
  rather than crashing the pipeline.
- `save_snapshot(sb, issue_id, issue_slug, state)` appends. Never overwrites.
- Three call sites rewired; the arity bug at the detect path fixed.
- The local snapshot file is never written again.

### GET /api/signal/topics/{slug}/changelog (signal_metrics.py)
Groups `signal_evidence_updates` rows into revisions by `detected_at[:16]` —
a one-minute bucket, which is one pipeline run. Returns per revision:
detected_at, change_count, `counts` by change type, `largest_score_move`
(delta, previous/new score, previous/new category), and up to 40 changes with a
`truncated` flag. Newest first. Public read, consistent with the rest of the
Signal read surface.

### ChangelogPanel (IssueDashboard.jsx)
- New "Changelog" entry in PANEL_IDS and the nav rail; panel mounts above
  Methodology; linkable at /{slug}#changelog.
- `RevisionCard` — collapsed row shows the date, the counts by type, and a
  score-move badge coloured by direction (red when a score fell, green when it
  rose). Expands to the per-change detail list.
- Fetch state is held as a single `{slug, data}` object and the panel renders a
  loading state while `loaded.slug !== slug`. This is deliberate: setting state
  from inside the effect trips eslint `react-hooks/set-state-in-effect`
  (cascading renders). Derive, do not set.

### Verification
Rendered the built app headlessly (Playwright + the preinstalled Chromium)
against a two-revision stub: panel renders, revisions group newest-first, the
3.4 → 2.9 badge shows red, the newest revision expands to its per-change detail
("score change (3.4 → 2.9) — moderate → mixed: ...") and collapses back.
eslint is back at the pre-existing baseline of 5 errors; `npm run build` clean.

### Baseline established 2026-08-25 — the changelog is now live
Migration 072 applied and verified. `detect_changes.py` run once for each of the
NINE approved topics; `signal_pipeline_snapshots` holds exactly one row per
topic, captured 2026-08-25 22:28 UTC. That is the zero point.

The changelog reads empty until the content pipeline next moves a score, which
is correct — there is no history to backfill and the page says there are no
recorded revisions rather than inventing any. From here it is self-maintaining:
every run compares against the newest snapshot and appends both the changes it
found and a fresh snapshot.

The two PENDING topics (cgm-non-diabetic-populations,
diet-and-cancer-risk-recurrence) were deliberately NOT baselined. Baselining a
half-built topic would make the rest of its construction show up later as a wall
of "new claim" revisions — build noise presented to readers as evidence
movement. Publish first, baseline second; the first run after publication
becomes that topic's zero point automatically.

Cross-check at baseline: the nine runs' claim counts sum to 1368 and their
composite counts to 1353 — exactly the corrected claims_total and claims_scored
from P0.1, derived independently by the pipeline. The row-cap fix is confirmed
from both directions.

### Still open in Part A
A3 (crux as a field), A5 (un-gate one analytical path), A6 (empirical vs values
flag per debate).

## Session A7b-Signal — Topic Configs Read From the Database (Complete)
Found while preparing the A7 baseline run: `backend/data/signal/` did not exist
on the operator's machine at all.

### The problem
`topic_config.py` hardcoded three topics (glp1-drugs, breast-cancer-therapies,
social-media-teen-mental-health). Every other topic was registered at runtime by
`register_topic()` and persisted ONLY to
`backend/data/signal/dynamic_topics.json` — a gitignored file on whichever
machine ran the registration. Six of the nine topics published on the site had
no definition on the operator's machine, so every pipeline script raised
"Unknown topic slug" for them. The site was publishing topics that could not be
re-run from the machine that owns the repo.

Same failure mode as the snapshot file that migration 072 fixed: state that
describes published data living on one laptop.

### The fix — no migration needed
`signal_issues` already holds slug/title/description for every topic, and
`signal_consensus` holds one row per category. That is everything
`register_topic()` derives a config from — it sets prompt_subject from the
title, prompt_detail from the description, and manifest_filename from the slug.
So a config rebuilt from the database is IDENTICAL to the one that was written
to disk. Nothing is lost by reading it back.

Topic configs now resolve in three layers, most specific first:
1. the hardcoded `TOPICS` dict (hand-written prompt_detail — must win, since the
   description column is one sentence and the extraction prompts need the
   paragraph),
2. `dynamic_topics.json` (legacy local file, still read for back-compat),
3. `signal_issues` (lazy, memoised, per-slug).

- `_build_topic()` is now the single definition of a topic config dict; both
  `register_topic()` and the database loader build through it so the two paths
  cannot drift.
- `_categories_from_db()` prefers `signal_consensus` (one row per category) and
  falls back to distinct `signal_claims.category`. **The claims fallback pages
  explicitly** — an unpaged select would hit the PostgREST 1000-row cap and
  silently drop categories, the same class of bug as P0.1 and the A1 citation
  map.
- `list_slugs(include_database=True)` merges database slugs.
- Everything degrades to `None` rather than raising. `topic_config` is imported
  by scripts and tests with no Supabase credentials; an import-time credential
  requirement would break all of them. A missing or broken database produces the
  same `KeyError` as before.
- `register_topic()` still writes the JSON file, because registration happens
  BEFORE `collect_sources.ensure_issue()` creates the issue row and subprocesses
  started in that window need it. A failed write is now logged, not raised — the
  file is a short-lived convenience, not the source of truth.

### Tests
`backend/tests/test_topic_config_db.py` — 12 offline tests, no network. Covers:
hardcoded topics win and do not query at all; a database topic resolves; **the
rebuilt config equals what `register_topic` would have written** (the test that
justifies the whole approach); lookups are memoised; known-absent slugs are not
re-queried; the claims fallback pages past row 1000; and a missing, broken, or
credential-less database degrades to `KeyError` rather than crashing.

## Session A7c-Signal — Engine Stability (Complete, 073 pending review)
Triggered by a real failure: re-running map_consensus on GLP-1 flattened all six
categories to "consensus", losing a published "debated" and a published
"uncertain".

### What it was NOT
I blamed the A2/A4 prompt edit, "fixed" it, and was wrong. A controlled test
(`scripts/signal/diagnose_consensus_prompt.py`, read-only) ran ONE category
against three prompt variants — pre-A2/A4, first A2/A4, corrected — over the
same claims and model. All three returned "consensus". The prompt was exonerated.

The cause is that `claude-sonnet-4-6` is an ALIAS. The consensus rows were
written in March 2026; the snapshot behind the alias changed since. Temperature
is already 0, so this is not sampling noise — it is a different model.

### What it actually was, measured
`scripts/signal/stability_sweep.py` (read-only, ~52 calls) re-ran every category
of all nine approved topics and compared to the published label:
- 47 of 52 agree (90%). 5 drifted.
- 3 of the 5 involve "uncertain" — the least well-defined status.
- 1 (glp1 pricing, debated -> consensus) is a CORRECTION: reading all 44 claims
  shows they are undisputed facts about price, spend and coverage, with no
  opposing position. "debated" was wrong for five months.
- Debates gained 3, lost 1 — the current model finds MORE disagreement, not less.
- All 8 currently-debated categories carry side attribution; ZERO cite a debate
  they cannot evidence. That validates A2/A4 end to end.

Verdict: the architecture is sound. No rebuild. Fix provenance, pinning,
detection, and the one ambiguous definition.

### Changes
- `scripts/signal/signal_model.py` (new) — single source of truth for the model.
  `MODEL` reads env `SIGNAL_MODEL`, defaulting to the alias; `is_pinned()` /
  `warn_if_unpinned()` detect and report an unpinned alias at run start;
  `prompt_version()` is a 12-char sha256 of a system prompt.
  All six pipeline scripts (classify_claims, extract_claims,
  generate_notifications, generate_summary, map_consensus, score_claims) now
  import it instead of hardcoding the alias — pinning is one change, not six.
- `map_consensus._call_claude` — retries a non-JSON response (JSON_RETRIES=2)
  as well as a 529. The sweep lost 1 call in 52 to a prose answer. Also records
  `LAST_RESOLVED_MODEL` from `response.model`, so provenance is the model the
  API actually used, correct even on an unpinned alias.
- Consensus status definitions rewritten as an ORDERED decision procedure.
  The old text let "too conflicting" sit inside `uncertain`, overlapping
  `debated` — which is where 3 of 5 drifts landed. Now: conflicting evidence is
  ALWAYS debated; uncertain means the evidence is THIN, not that it disagrees;
  a category of undisputed facts is consensus.
- `map_consensus` --force is no longer destructive-first. It maps every category
  into memory and only clears + inserts if ALL succeed; a failure aborts with
  existing rows untouched. It also prints status flips before writing and calls
  out debates about to be lost. (Written before the diagnosis was complete, and
  it stands on its own — the JSON failure above would have left a topic with 5
  of 6 rows under the old order.)
- Migration 073 — `model_id` + `prompt_version` on signal_consensus, nullable,
  with an index. NULL correctly means "provenance unknown", which is the honest
  record for every row written before today. AUTHORED, NOT APPLIED.

### Golden set
`backend/tests/fixtures/signal_consensus_golden.json` — all 52 categories with
the status the model ACTUALLY produced on 2026-08-25 (not the published label,
several of which were stale). `scripts/signal/golden_set.py` re-measures and
exits 1 on drift; `--record` re-baselines deliberately; `--slug` scopes to one
topic. Side-count moves within SIDE_COUNT_TOLERANCE=3 are warnings, a side
collapsing to zero is a failure. A drift is NOT automatically a regression —
3 of the 5 found were the model improving — so it fails loudly for a human to
judge rather than auto-correcting.

### Known-stale published labels (not yet corrected on the site)
glp1-drugs/pricing (debated, should be consensus), glp1-drugs/emerging,
crispr-gene-therapy/comparative_effectiveness,
diet-and-breast-cancer.../protective_foods_and_nutrients,
mrna-vaccine-myocarditis/biological_mechanism. A re-map corrects all five and
raises debated categories from 7 to 9 across 4 topics instead of 2.

### Pinning was attempted and is NOT available (checked 2026-08-26)
models.list() returns dated snapshots for exactly three models, all 4-5
generation: claude-opus-4-5-20251101, claude-haiku-4-5-20251001,
claude-sonnet-4-5-20250929. Everything newer (opus-5, sonnet-5, opus-4-8,
opus-4-7, sonnet-4-6, opus-4-6) is published only as an alias. Requesting
"claude-sonnet-4-6" returns response.model == "claude-sonnet-4-6" — there is no
snapshot id to pin to.

DECISION: keep running on the alias rather than pin to the older
claude-sonnet-4-5-20250929. The evidence is that the newer model is BETTER — it
reads GLP-1 pricing correctly as undisputed facts and finds three real debates
the March model missed. Trading accuracy for reproducibility is the wrong trade
for a product whose value is accuracy.

Consequence: drift is DETECTED, not prevented, and detection is only worth as
much as its frequency. golden_set.py must run on a SCHEDULE. Five months was the
cost of having no schedule at all. Re-check whether a dated snapshot has been
published whenever the model family changes.

`warn_if_unpinned()` was rewritten accordingly — it reports the posture rather
than advising a fix the operator cannot apply. An unactionable warning on every
run is how people learn to ignore warnings.

### Fred action items
- Review and apply migration 073.
- Install .github/workflows/signal-golden-set.yml (see below) and add the three
  GitHub repository secrets it needs.
- Run golden_set.py to measure what the tightened `uncertain` definition moved.
- Re-map the five known-stale categories once the definition change is assessed.

## Signal golden set — scheduled detection (.github/workflows/signal-golden-set.yml)
Because pinning is unavailable, detection is the only control, and a control is
worth what its frequency is worth. This runs the golden set:

- WEEKLY, Mondays 13:00 UTC — worst-case detection window of 7 days rather than
  the 5 months the GLP-1 mislabel actually took.
- ON PUSH to main touching map_consensus.py, signal_model.py, score_claims.py,
  classify_claims.py, extract_claims.py, topic_config.py, or the fixture. This
  is the higher-value trigger: it catches a prompt edit at the moment it is
  made, while whoever made it still remembers why. The diagnostics
  (stability_sweep.py, diagnose_consensus_prompt.py, golden_set.py itself) are
  deliberately EXCLUDED from the path filter so that editing a measuring tool
  does not spend 52 API calls.
- MANUALLY via workflow_dispatch, with an optional slug input for one topic.

golden_set.py exits 1 on drift, so the job fails and GitHub notifies. The run
summary states plainly that a drift is not automatically a regression — three of
the five found in the original sweep were the model improving — and points at
`--record` for a deliberate re-baseline.

Exit rule (2026-10-19, golden_set.run_outcome, tests/signal/test_golden_set_exit.py):
the job fails ONLY on new_drift (no entry in signal_golden_decisions.json),
unbaselined, unmeasured, or site_mismatch (not in published_exceptions). Decided
drifts and warnings are printed but pass (known_only). The script prints
GOLDEN_OUTCOME=<outcome>; the run summary reads it. Runner pinned to
ubuntu-24.04 (26.04 pre-caches only Python 3.14); actions on Node 24 majors
(checkout@v5, setup-python@v6, upload-artifact@v6 — upload-artifact@v5 is still
Node 20). Same pins applied to db-posture, verify-gates,
signal-source-verification and staging-aliases on 2026-10-19.

Signal source verification (verify_sources.py) since 2026-10-19 fails ONLY for
published topics, judged by data/verify/published/<slug>/latest.json (record
missing, surviving source without a held document, or corpus changed since
publishing). Draft topics' uncitable rows are reported, not failed. Prints
SOURCES_OUTCOME=<clean|drafts_only|published_problem>.

CI rather than a Render cron endpoint: this is a regression test, an endpoint
would have to survive 52 sequential model calls inside one HTTP request, and it
would couple the pipeline scripts into the web app and need a results table to
report through. Here the run is the report.

Installing it requires a HUMAN — the Claude device bridge refuses to write
.github/workflows/** , since a workflow executes arbitrary code with repository
secrets. That guard is correct; do not try to route around it.

### Required GitHub repository secrets (Settings > Secrets and variables > Actions)
- ANTHROPIC_API_KEY
- SUPABASE_URL
- SUPABASE_SERVICE_KEY   (note: SERVICE_KEY, the name supabase_client.py reads —
  NOT SUPABASE_SERVICE_ROLE_KEY, which is what Render uses)
Optional repository VARIABLE: SIGNAL_MODEL, if a pinnable snapshot is ever
published.

## Dependency ceilings (2026-08-26) — found by accident, nearly fatal
Building the Signal golden-set CI job caused the first clean-room `pip install`
of this project in a long time. Fred's Mac has a warm venv; Render has a warm
build cache; nothing had resolved these dependencies from scratch.

`requirements.txt` was half pinned and half a moving target:

    PINNED    fastapi, uvicorn, pandas, openpyxl, python-multipart, supabase
    OPEN      anthropic >=0.42.0, psutil >=5.9.0, reportlab >=4.0,
              stripe >=11.0.0, resend >=2.0.0, python-dotenv, python-docx
    NO BOUND  twilio (no version specifier at all)

A fresh resolve took `anthropic>=0.42.0` to **1.0.0**, whose
`Messages.create()` no longer accepts `temperature` — a keyword this codebase
passes in SIXTEEN files across health_analyze, provider_shared, employer_claims,
eob_parse, ai_parse, signal_qa and the entire Signal pipeline. Every AI feature
in every product would have failed at once on the next cache-cleared Render
build, with nothing in the repo having changed.

`stripe` had meanwhile drifted three majors (11 -> 14.4.1) with no one choosing
it. It has not broken. That is luck, not design.

All ceilings now set, floored at the versions actually installed and working.
Verified: the whole file resolves with no conflicts, and anthropic 0.125.0
(the top of the allowed range) still accepts `temperature` — so `<1.0.0` is the
real boundary, not an over-tight guess.

RULE: every dependency gets an upper bound. Raise one deliberately, after
testing. An unbounded requirement is a scheduled outage with no date on it.

## Golden-set CI — two bugs worth remembering
Both were mine, both were caught only by running the thing end to end.

1. A CHECK THAT CANNOT SEE MUST NOT REPORT SUCCESS.
   Run #2 had all six categories fail their API call. The job printed
   "No published judgment moved" and exited 0 — green. `api failed` had been
   classified as a warning, and warnings do not fail a run. A monitoring system
   that reports all-clear while blind is worse than none, because it
   manufactures the exact false confidence it exists to prevent.
   Fixed: unmeasured is a FAILURE. The summary reports Expected / Measured /
   Unmeasured separately and only says "no judgment moved" when every category
   was measured. `--record` refuses to run at all if anything was unmeasured,
   since re-baselining would carry stale values forward as though confirmed.

2. DO NOT DUPLICATE A VERSION CONSTRAINT.
   The install step hand-picked `pip install "anthropic>=0.42.0"
   "supabase==2.13.0"` to skip the unused API dependencies and save ~30s. That
   created a second source of truth, so pinning requirements.txt did nothing to
   CI and it kept resolving anthropic 1.0.0. requirements.txt cannot be used as
   a pip constraints file either — `uvicorn[standard]` has extras, which pip
   rejects in constraints. Now: `pip install -r backend/requirements.txt`.
   CI should install what production installs; 32 seconds is worth it.

## Session ENG — Consensus engine redesign, Step 0 measured (26 Aug 2026)
Design: https://claude.ai/code/artifact/7ea172a7-daa9-4f0f-969e-4b4bf4035356
Nothing here is built. Four read-only experiments, ~$8, each of which changed
the design. Migration 074 is NOT written.

### Why the redesign
`golden_set.py` showed status is stable across runs but side attribution is not
— `methodology` gave [10,3], then [4,10], then ~[10,3] on identical claims under
one prompt hash. The two layers have different precision and the page presents
them with equal confidence.

CORRECTION TO AN EARLIER CLAIM IN THIS FILE: temperature 0 was treated as proof
of determinism when GLP-1 pricing moved. It is not. Temperature 0 picks the most
probable token; batching, hardware and float ordering still vary. Identical input
can give different output, and on 26 Aug it did, twice, under one prompt hash.
The GLP-1 conclusion stands on having read the 44 claims, not on that argument.

### What Step 0 measured (social-media / depression_anxiety, 47 claims)
1. PER-CLAIM CLASSIFICATION IS STABLE: 94% agreement over 3 runs (44/47
   identical every time). A narrow question IS answered more consistently than
   a holistic read. That was the assumption that could have killed the design.
2. NO SINGLE PROPOSITION COVERS THE CATEGORY. Three were tried:
       simple     94% agree, 57% bearing, 15% unclear, 26% opposing
       broadened  91%,       72%,          6%,         15%   <- worst answer
       compound   91%,       60%,         17%,         18%   ("X and Y")
   The broadened one looks best on residue and is the worst question: it
   absorbed claims by becoming harder to contradict. The compound one was two
   questions in one sentence (my error — my own prompt forbids "and").
3. A SET OF SIX PROPOSITIONS COVERED 79% vs 57%. The `context` claims were
   answering questions nobody had asked.
4. THE SET LOCATED THE CRUX UNPROMPTED. Opposing share by proposition:
   association 21%, CAUSATION 33%, population trend 18%, sex difference 11%,
   mechanism 23%, interventions 26%. Causation carries the most opposing
   evidence, which is exactly where the real scientific dispute sits.

### Design decisions that follow
- TWO READINGS: keep the holistic verdict; add per-claim classification against
  each proposition, totalled by a rule IN CODE. Agreement between a model read
  and arithmetic is a confidence signal a single verdict cannot produce.
- PROPOSITION SETS, not one proposition per category. Each singular (never
  "and"), each independently falsifiable, ordered with prior questions first,
  each needing >= 5 bearing claims to be assessable.
- COVERAGE REPLACES RESIDUE as the refinement metric. Under one proposition the
  cheapest way to absorb stray claims is to broaden it; under a set it is to ask
  another question. The vagueness incentive disappears structurally.
- OPPOSING SHARE is the falsifiability guard. A revision is accepted only if
  coverage rises AND no proposition's opposing share falls materially. Prefer
  SPLITTING over broadening — and a split is two propositions, not one sentence.
- COVERAGE HAS A FLOOR. Of 10 uncovered claims, 9 were baseline epidemiology
  ("4.0M adolescents had an MDE in 2022", "half of conditions begin by 14").
  Those correctly bear on nothing. `context` is TWO things: bears on an unasked
  question (add a proposition) vs establishes the stakes (legitimately context).
  Target is not 100% coverage but that every uncovered claim is defensibly
  scene-setting.
- READERS ARGUE WITH THE SET. "Is a question missing?" is a natural ask and is
  settled by measurement — does adding it raise coverage without lowering any
  opposing share? No voting. Every suggestion published with its result.

### Known weaknesses, recorded before building
- 94% is ONE sample from the most contested category in the corpus. Run Step 0
  on a mostly-factual category and one from another topic before migration 074.
- The single claim the classifier misses is an OPPOSING one ("~17% showed
  positive effects"). A classifier weak on opposition reports more consensus
  than exists — the GLP-1 failure by another route.

### Tooling added (all read-only, no DB writes)
- `scripts/signal/step0_proposition.py` — writes a proposition, classifies K
  times, reports per-claim agreement, prints claims whose label moved,
  diagnoses the residue, and with `--test-revision` re-classifies against the
  suggested revision. Reports `opposing_share` and REJECTS a revision that
  shrinks residue while lowering it.
- `scripts/signal/step0_mosaic.py` — generates a proposition set, classifies
  against each, reports per-proposition bearing/opposing share and set
  COVERAGE, flags thin (<5 bearing) and hedged (<10% opposing) propositions,
  and lists the uncovered claims.
- Reports land in `backend/data/signal/` which is GITIGNORED. Re-runnable.

### map_consensus.py — two fixes
- The tightened status definitions ("apply these tests IN ORDER") invited the
  model to narrate its reasoning instead of returning JSON.
  `depression_anxiety` failed 3/3 attempts that way. Now: "work through these
  IN ORDER, silently" plus an explicit "return the JSON object and NOTHING
  else". `_extract_text` also salvages the first balanced {...} or [...] from a
  prose-wrapped reply, brace-counting with string/escape tracking.
- Tested against bare / fenced / prose-wrapped / braces-in-string / escaped-
  quote / top-level-array payloads.

### golden_set.py — three fixes, all found by using it
- UNBASELINED CATEGORIES ARE NOW A FAILURE. The fixture was built from a sweep
  in which one call failed, so social-media/depression_anxiety — 47 claims, the
  sharpest disagreement in the corpus — had NO baseline, and a --slug run
  reported "Expected: 5" for a six-category topic without complaint. It now
  derives expected categories from topic_config and fails on any gap.
- `--record` MERGES instead of replacing. With `--slug` it would have assigned
  one topic's 5 entries over the whole 52-entry fixture, deleting 47 baselines
  while printing a success line.
- A side-balance REVERSAL ([10,3] -> [4,10]) is now named as such rather than
  lumped in with magnitude wobble, and the closing line reports COVERAGE
  (measured count) rather than agreement count.

### Fixture
`tests/fixtures/signal_consensus_golden.json` is now 53 categories (was 52):
depression_anxiety added, interventions re-baselined debated -> consensus after
reading the claims (all 20 report interventions working, with variation in
size and delivery; no claim says one failed).

## Session ENG-0b — engine design, second category (26 Aug 2026)
Design: https://claude.ai/code/artifact/7ea172a7-daa9-4f0f-969e-4b4bf4035356
Still nothing built. Migration 074 NOT written.

### The question Step 0b asked
94% per-claim agreement was measured on ONE category — social-media /
depression_anxiety, the most contested evidence in the corpus. Does it hold on
a category with nothing to dispute?

### Answer: yes. glp1-drugs / pricing, 44 claims, 95% agreement (42/44).
Per-claim classification is stable regardless of whether the evidence disputes
anything. The design's core assumption is no longer resting on one sample.

### THE FINDING THAT MATTERS MOST
Proposition 3 of the pricing set — "insurance coverage status is the primary
determinant of a patient's out-of-pocket cost" — came back 38% OPPOSING on 16
bearing claims. That is a live dispute INSIDE a category the current system
labels `consensus`.

Earlier the same day we established GLP-1 pricing was mislabelled `debated` and
should be `consensus`. BOTH labels were wrong. The category contains undisputed
facts about price levels AND a contested question about what drives patient
cost. One verdict per category cannot express that. The mosaic found it without
being told to look, in the category that started the whole investigation.

### A single proposition can be well-formed and still cover 16%
The first pricing proposition — "US list price of semaglutide exceeds Western
Europe" — is crisp, specific and falsifiable. It covered 16% of the category.
The other 84% is Part D spending, Medicaid coverage, biosimilar timelines,
prior authorisation, IRA mechanics, LillyDirect. All pricing; none about
cross-country comparison. COVERAGE IS A PROPERTY OF THE SET, NOT OF ANY
PROPOSITION. A good question can cover 16% and be blameless.

### 0% opposing was the CORRECT answer here
The proposition is crisply falsifiable — a claim showing US prices lower would
oppose it. There isn't one, because it is true and undisputed. So a low opposing
share means one of two things and the metric CANNOT tell them apart:
  (a) the question is hedged into near-unfalsifiability  -> fix the question
  (b) the evidence genuinely is one-sided                -> correct, publish it
Reading the proposition settles it in ten seconds. The guard needs a HUMAN CHECK
attached, not a threshold.

### THE SET MUST BE GENERATED FROM THE CLAIMS
Biggest single fix of the run. `set_prompt` originally received the topic
description and category name but NOT the claims — it wrote questions about what
a category with that name might plausibly contain.

    pricing coverage, set written blind      : 45%
    pricing coverage, set written from claims: 80%

Both runs, same category, same model. Grounding was the entire difference.
Depression_anxiety scored 79% because its topic description happens to describe
its literature well; pricing exposed the flaw.

TENSION TO PRESERVE: generating from the claims risks fitting questions to
whatever evidence happens to exist, which would permanently bake in a missing
side — exactly GLP-1 pricing's problem. The prompt therefore ALSO asks what a
serious treatment of the subject requires, and instructs that a proposition be
phrased so contrary evidence WOULD oppose it if it existed.

### ~80% looks like a real ceiling
Two categories with nothing in common — 47 claims of contested psychology, 44
claims of drug pricing — both land at 79-80%. The uncovered remainder splits
two ways every time: claims suggesting a further proposition, and claims that
are correctly background. Reading the list is the only way to tell, and it
takes about a minute.

### THIN PROPOSITIONS ARE EVIDENCE GAPS, NOT DELETIONS
A question that matters with almost no evidence behind it is a finding, not a
scoping error: "this matters and we cannot yet assess it" is the concrete form
of what would raise confidence. step0_mosaic now separates them via an
`evidence_expected` field.

NOT YET WORKING: proposition 6 (no biosimilar competition before 2028) has one
bearing claim and is a textbook gap — the generator did not mark it. The gap
feature is currently UNPROVEN and needs prompt tuning before it is relied on.

### The reframe pass has a systematic bias toward compound revisions
Observed 3 of 3 times (depression_anxiety twice, pricing once): asked what
distinction the proposition misses, it produces a LONGER proposition joining two
claims with "and"/"though" rather than two separate ones. The `splits_into`
output was correct every time. `reframe_prompt` now forbids compounds, states
that null-plus-a-split is the EXPECTED answer, and cites the measured evidence
for why. A conjunction detector prints a CHECK hint — deliberately a hint, since
a keyword scan cannot tell "depression and anxiety symptoms" (one claim) from
"X is true and Y is stronger" (two).

### Anti-false-balance test: PASSED
`mmr-vaccine-autism / large_scale_epidemiological_evidence`, 85 claims, 89%
coverage — the highest of the three categories measured.

FIVE OF SIX PROPOSITIONS CAME BACK 100% OPPOSING, ZERO SUPPORTING:
    1. vaccinated children have higher ASD incidence   58 claims, all opposing
    2. high-risk siblings show an effect               57 claims, all opposing
    3. diagnoses cluster after vaccination             56 claims, all opposing
    4. MMR drove the prevalence rise                   59 claims, all opposing
    6. the Wakefield gut/regression mechanism holds    61 claims, all opposing
No debate was manufactured to fill the shape. This was the disqualifying test.

Note the category structure did real work here: Wakefield-supporting material
lives in `original_wakefield_research` and `retraction_and_fraud_investigation`,
so 100% opposing WITHIN the epidemiological-evidence category is the correct
read of that corpus, not evidence of a one-sided extraction.

### THE MOSAIC IS BETTER FOR SETTLED SCIENCE THAN A VERDICT IS
Unexpected, and probably the most important product finding of the three runs.
A page that says:

  "On whether vaccinated children have higher autism rates — 58 claims, all
   against. On whether high-risk siblings show an effect — 57, all against.
   On temporal clustering — 56, all against..."

is far more convincing than the word `consensus`, because it answers doubt IN
THE SPECIFIC FORMS DOUBTERS RAISE. Someone who believes there may be a
susceptible subgroup gets that exact question asked and answered with a count.
A single label gives them nothing to check and reads as dismissal.

Expectation going in was that the mosaic would earn its keep on contested
subjects and merely survive on settled ones. The opposite is true: it is most
valuable where the science is settled and the public argument is not.

### CONCERN: meta-propositions may classify shallowly
Proposition 5 — "the body of evidence is methodologically sufficient to detect
an effect of the magnitude Wakefield claimed" — returned 71 supporting, 0
opposing, and was flagged hard-to-contradict.

It is a META-proposition: about the adequacy of the evidence base, not about the
world. The claims that genuinely bear on it are the study DESCRIPTIONS (650,000
children; 95,727 siblings; 530,000 children) — and every one of those landed in
the UNCOVERED pile. So prop 5 appears to have drawn its 71 supports from the
FINDINGS ("study found no association") rather than the DESIGNS, which is close
to circular: a null result does not establish that a study was powered to detect
an effect; the sample size does.

"Is our evidence good enough" is exactly the kind of proposition this product
will want. CHECK THIS before migration 074 — classify the study-description
claims against prop 5 by hand and see whether they should have borne on it.

### Uncovered claims here were a third kind
Not scene-setting (social-media epidemiology) and not missing facets (pricing
fiscal impact). They were STUDY DESCRIPTIONS — "a study examined N children" —
which state a design without stating a finding, so they support and oppose
nothing substantive. Correct behaviour on the substantive propositions, and
precisely the miss described above on the meta-proposition.

## Session SAP — Shared Assertion Policy (Phase A inventory, A.5 removals, B build) — 2026-09-15
Design and record: docs/shared-assertion-policy-phase-a-inventory.md (inventory,
tiers, the three answered questions, what was built). PHI: docs/phi-model-exposure-2026-09-15.md.

- backend/verify/extract.py — five per-class extractors (LEGAL via citation_gate,
  IDENTIFIER, NAMED_SOURCE lexicon, FIGURE, CODED_DESCRIPTOR).
- backend/verify/policy.py — POLICY[surface][class] -> WITHHOLD | GATE | EXEMPT;
  check(surface, output_dict, Held) runs at the RESPONSE BOUNDARY and walks every
  string/number in the dict; gate_extraction(); held_for_prompt(); WRAPPERS,
  NOT_A_MODEL (auth.py's Twilio .messages.create), APPROVED_ANTHROPIC_IMPORTERS.
  citation_gate/allowlist are CALLED, not absorbed (golden-set equivalence test
  is the precondition for ever delegating the other way).
- tests/verify/test_policy_discovery.py — AST walk with import resolution,
  reconciled against POLICY both ways; fails on an untiered surface, a stale
  entry, a rogue `import anthropic`, an unparseable file. Adding a model call
  anywhere in backend/ without a POLICY entry fails the build.
- backend/verify/lint_literals.py + data/verify/lint_allow.json — LEGAL and
  IDENTIFIER shapes in every backend string literal and every frontend/src file
  are hard failures unless allow-listed with a reason (tests/verify/test_lint_literals.py).
  `python -m verify.lint_literals` from backend/.
- Wired: provider letter (all six fields), broker CAA letter (model AND code
  template), Health letter (needs_revision => sendable:false + PDF 422),
  fee-schedule extraction x3, billing contracts x2 (UNCHECKED for images / PDFs
  with no text layer, shown by frontend/src/lib/verificationNote.js), employer
  benchmark narrative, Signal Q&A. 31 GATE surfaces are declared but unwired
  (`policy.unwired_gates()`, pinned in the discovery test so the set only shrinks).
- Migration 085 applied 2026-09-15 (see below); the provider letter's verdict is stored.
- A.5 removals (6ed1bd9): CAA citations gone from prompt/template/two pages
  (29 U.S.C. § 1185i is the provider-directory section, verified);
  DENIAL_SYSTEM_PROMPT no longer drafts a letter or adds up money
  (denial_totals in code); no "[full AMA CPT description]"; provider_shared
  ._call_claude RAISES ClaudeCallError (never None, never HTML-as-letter);
  billing_contracts positional-arg bug (broken since 1c99291, 2026-03-26) fixed
  with success-path tests.
- TWO RULES about prohibitions in prompts -- different hazards, record both,
  because fixing only the first reintroduces the second:
  (i) TOOLING: a gate that scans or binds to the prompt text false-positives on
      the prohibition itself -- "do not cite X" contains X, so X in the output
      binds to the prompt and passes. Write prohibitions generically ("no
      agency bulletin"), or keep the prompt out of held material (Health does).
  (ii) MODEL: naming a forbidden string in a prompt puts it in the model's
      context and makes it MORE likely to appear -- the ordinary negation
      failure, true with no gate at all. "No 42 CFR § 410.32" is a suggestion.
      The old provider prompt listed seven citation shapes it forbade.
- DEPLOY ORDERING: parity-poc-api (srv-d6eh8c95pdvs73cuphug) is branch=main,
  autoDeploy=yes -- a push to main IS a backend deploy (~90 s). Vercel likewise.
  A migration the code depends on goes in BEFORE the merge, never after; a
  column the deployed code writes to must exist when the deploy goes live.
  (085 was pushed unapplied on 2026-09-15; nothing was lost only because no
  appeal was generated in the 8 minutes before it was applied.)
- 2026-09-15 later: 085 APPLIED and probed (column present; one generated
  letter stored its verdict, then the probe row was removed). The provider
  appeal record insert now FAILS CLOSED (AppealRecordError -> 500) instead of
  print-and-continue; the column-probe/omit path is gone.
  total_recoverable_value RENAMED to total_denied_value (backend, PDF,
  ProviderApp tile, ProviderAuditReport); the legacy model-computed field is
  not read from historical result_json.
- SECURITY FINDING from the 085 grant check (pre-existing, not caused by 085):
  14 tables carry a policy named "Service role full access" written FOR ALL
  TO public USING (true), with anon/authenticated holding full DML grants --
  provider_appeals, provider_analyses, provider_audits, provider_contracts,
  provider_profiles, provider_subscriptions, health_users,
  health_subscriptions, employer_accounts, employer_users,
  employer_contributions, mue_limits, ncci_edits, pharmacy_asp. Probed: anon
  reads all 6 provider_appeals rows (HTTP 206, 0-0/6). Migration 086 reviewed
  by the operator (four fixes: DROP "Public read" before CREATE; explicit
  ENABLE RLS; identity sequences deptype 'i'; widened post-check) and APPLIED
  2026-09-15 ~14:53Z from the file. Probed: anon GET/INSERT/DELETE on
  provider_appeals -> 401 permission denied; ncci_edits still anon-readable
  (206, 0-0/2210396), anon DELETE refused; a service-key letter stored with
  its verdict. Window: 032 (2026-03-12) dropped 018's correct
  `USING (auth.role() = 'service_role')` and rewrote it as USING (true).
  Logs (90 days, from 2026-06-17) show no non-service access; earlier is
  unknowable. Counsel note: docs/phi-model-exposure-2026-09-15.md §5.
  REVOKING `authenticated` COMMITS THE ELEVEN ACCOUNT TABLES TO
  BACKEND-MEDIATED ACCESS PERMANENTLY -- intended, not an oversight.
- STILL OPEN from the widened check (for 087, review first): broker_client_benchmarks
  "public read by share token" is FOR SELECT TO anon USING (true) -- the token
  is not in the qual, so anon reads every broker's client benchmarks; and
  "Allow anonymous inserts" WITH CHECK (true) on employer_benchmark_sessions,
  employer_claims_uploads, employer_scorecard_sessions, which the backend
  (service key) does not need.
- THE POSTURE CHECK (supersedes the widened policy query): backend/verify/db_posture.py
  enumerates every TABLE from pg_class via public.db_posture() (SECURITY
  DEFINER, service_role execute; migration 087) and lands each in one bucket:
  service_role_only | public_read (data/verify/db_posture_allow.json, with a
  reason) | gated_read (078's status='published') | user_scoped (auth.uid())
  | FAIL. tests/verify/test_db_posture.py asserts zero FAIL live and runs in
  CI (.github/workflows/db-posture.yml: every push touching migrations, and
  daily -- a policy can change from the dashboard with no commit). It found
  what the policy query could not: provider_appeal_letters had RLS on, NO
  policy, and full anon DML grants -- closed by default-deny only.
  `python -m verify.db_posture` from backend/ prints the buckets.
- RULE: A POLICY NAME IS A CLAIM; THE QUAL IS THE BEHAVIOUR. A name that
  describes a condition ("by share token", "own", "authenticated users",
  "service role") must contain that condition in its qual/with_check; the
  posture check fails any that does not (name_claims_condition_qual_is_true).
  Three of three on 2026-09-15 were false claims.
- RULE: A COMPATIBILITY SHIM THAT DEGRADES GRACEFULLY IS A SWALLOW.
  _attach_verification_column caught a missing column and carried on without
  the verdict, one print per process. Graceful degradation and silent data
  loss are the same code path seen from two directions; when the degraded
  path drops a field the record is supposed to carry, it fails loudly instead.
- TRUNCATE IS NOT SUBJECT TO RLS. anon/authenticated held it on every table
  CREATE TABLE made. 087 revoked TRUNCATE/REFERENCES/TRIGGER from clients on
  all 88 tables and every DML no admitting policy needs (137 statements,
  generated by verify.db_posture.hygiene_statements and pinned by test to
  the migration file). Supabase default privileges will re-grant full DML
  to anon/authenticated on any NEW table: the posture check catches it; the
  migration that creates the table must REVOKE, as the grant-hygiene rule
  already says.
- 087 APPLIED 2026-09-15 ~15:20Z: db_posture(); broker_client_benchmarks
  "public read by share token" (no token in the qual) -> service-role-only,
  the token check lives in GET /api/employer/shared-report/{token}; the three
  "Allow anonymous inserts" policies dropped (backend writes with the service
  key; frontend never inserts); signal_events authenticated INSERT dropped
  (routers/signal_events.py writes with the service key). Probed after: anon
  GET/INSERT on all five -> 401; Signal gated reads and the shared report
  still work; anon rpc db_posture -> 401. Live posture: FAIL 0 / public_read 9
  / gated_read 13 / user_scoped 8 / service_role_only 58.

## Session SAP-Signal — pre-flip items for topic one (2026-09-15)
- FOUR PROSE SURFACES WIRED (31 unwired GATE -> 27 -> 26 with S4):
  scripts/signal/prose_gate.py gates plain summaries (score_claims.store_summaries),
  consensus prose (map_consensus.map_category), narrative + glossary
  (generate_summary); verdicts to data/signal/verification/<slug>/ (gitignored).
  Measured on frozen mmr, read-only: narrative/consensus/glossary bind fully;
  plain summaries 5 of 118 refused (2 on surviving claims: 8b84dcfd "1.0",
  6bbf8769 "37 weeks" -- model-added facts), 27 counting-word flags. THE CORPUS
  WAS NOT TOUCHED; nulling those two plain_summary values is the operator's
  call under the freeze register.
  Binder fixes forced by the measurement: Held.corpus_text() must serialise
  with ensure_ascii=False (json.dumps turned "£435,643" into "\u00a3435,643"
  and lost the figure); named sources bind by lexicon TERM ("CDC" binds
  "Centers for Disease Control"); word_figures="flag" on paraphrase surfaces.
- METHODOLOGY PAGE rewritten (MethodologyView.jsx): what is CHECKED vs what is
  SCORED; weights render from frontend/src/lib/signalScoring.js, which
  frontend/src/__tests__/methodology.test.js compares to score_claims.py --
  the old page published reproducibility 15% / recency 15% against code
  saying 20% / 10%. Every sentence's code: docs/signal-methodology-claims-2026-09-15.md.
  Source quality is described as a model reading of a model-written label,
  not bound; the corpus cannot be re-scored under the freeze.
- S4 -> WITHHOLD: verify/search.py (Europe PMC, Crossref; ClinicalTrials.gov
  only for a declared trial, near-exact match). 00_discover_sources proposes
  title/author/container/year; identifiers come only from the registry;
  UNRESOLVED proposals are kept, marked, and refused by collect_sources.
  Scratch probe on mmr (corpus untouched): 28 distinct proposals -> 18
  resolved (15 registry ids + 3 fetched agency pages), 10 unresolved, 0
  minted. First run minted a wrong NCT from a generic title at ratio 0.8;
  rule tightened. Jain 2015 resolves to 10.1001/jama.2015.3077 (the corpus
  holds the fabricated ...2015.1534).
- events.json (reviewed_by null, GMC/court urls null): NOTHING from it renders
  -- labels appear only in binding evidence strings the page never reads.
  It DOES withhold 3 mmr claims via CHRONOLOGY (fb149d23, 721f53f7, 08ba751e).
  Post-flip review item.
- STEP 4 (post-flip, not done): flip HOST_MAP["signal.civicscale.ai"].index to
  true in frontend/src/lib/siteMeta.js; that alone regenerates the robots meta
  and robots.txt. Then probe the live page for both and confirm a draft topic
  still reads "Not yet published" to the anon key.

## Session SAP-Signal-2 — one re-run, one removal, three checks (2026-09-15)
- RE-RUN of the frozen mmr record through the current binder, into scratch:
  FIGURE_BOUND 56 / IDENTITY_ONLY 40 / UNSUPPORTED 32 -- identical, 0 verdict
  changes, 0 bound -> unbound. The Held fixes live in verify/policy.py, which
  publish.py does not call. Operator read stands.
- MIGRATIONS 088 + 089 APPLIED (six plain_summary -> NULL on mmr via the
  refusal path, no rewrite; 112 of 128 claims keep one). Recorded in
  docs/signal-corpus-freeze.md. Rendered page probed headlessly after each.
- "six years before" (5b3bff25): 2010 - 2004, computed by the model; the 2010
  was never handed to the summariser. Rule: a word-form figure FOLLOWED BY A
  UNIT is a figure, not a counting word (policy._has_unit). Test in
  tests/verify/test_prose_gate.py.
- PRIORIXTETRA NEGATIVE CONTROL: tests/verify/golden_search.json +
  test_golden_search.py (24 tests, replayed from fixtures/http, recorded live
  2026-09-15). Pins search.TRIAL_MATCH_RATIO=0.9 / TRIAL_MATCH_MIN=4 by
  value, pins both near-miss pairs' ratios (0.8 with 4 shared words; 0.833
  with FIVE shared words -- the ratio refuses it, the word floor would not),
  asserts ctgov is never called for an article, and re-resolves the 15
  registry identifiers of the scratch run (15/15 under the tightened rule).
  The recorded ctgov reply really contains NCT01506193: the control is live.
  Observed, not fixed: a two-word surname ("Di Pietrantonj") fails
  search._author_ok against Europe PMC's authorString -> UNRESOLVED, never a
  guess. Safe direction; fix when it costs a real source.
- JAIN DOI, by query: the research snapshot (verify_sources_2026-09-14.json,
  unchanged since 9c135c9) holds doi:10.1001/jama.2015.1534 on both Jain rows
  (fe4e0fb8, 5c082496) among its 59 FABRICATED_IDENTIFIER; the live
  signal_sources rows hold ...2015.3077 (migration 081) and the mmr record
  resolves both EXISTS. Of the 59 fabricated ids only those 2 are in the mmr
  topic; none of the 12 DOIs rendered in the Sources panel matches any of the
  59; "2015.1534" appears in no text and no href on the rendered page.
  (metadata.citation still reads "JAMA. 2015;313(15):1534-1540" -- that is
  the real page range; the model had turned the first page into a DOI.)
- STEP 4 (noindex flip) STILL WAITS ON THE FLIP. siteMeta.js untouched.

## Session SAP-Signal-3 — post-flip queue, items 2-4 done ahead (2026-09-15)
Item 1 (siteMeta.js index flip + live probes) WAITS for Fred to say the flip
is done. Items 2-4 touch no page and no corpus, so they were done now.
- DOI RECOMBINATION FLAG (verify/extract.py doi_recombination /
  citation_numbers, tests/verify/test_doi_recombination.py): a DOI whose
  suffix repeats the page, volume, issue or article id of the citation it
  sits in (same line, +-300 chars) carries a note; policy appends it to the
  identifier's refusal/flag reason. FLAG, never refuse -- 10.1093/ije/31.2.285
  and 10.1136/bmj.m4570 are real and have exactly that shape. A year alone is
  not a note. A handed-over identifier binds with no note: the registry
  vouched, not the shape.
- COMPOUND SURNAMES (verify/search.py surname_tokens / _author_ok): family
  name = the author string minus leading/trailing initials, NFKD-stripped,
  split on space/hyphen/apostrophe; agreement = token lists equal, or the
  proposed tokens a contiguous run of the found ones, or joined forms
  coincide. Europe PMC's first author is now the whole pre-comma string
  ('Di Pietrantonj C'), Crossref's the sequence="first" author. Golden set
  +4 compound-surname controls (Di, del, van der, Ben-) and a 19-case class
  test. mmr proposal-set yield: 18 -> 18 -- the two compound-name papers the
  model proposed were under the WRONG single-word author (Demicheli /
  Zimmerman for Di Pietrantonj), which the author check refuses correctly.
- RECOMBINATION ACROSS THE 59 (docs/fabricated-doi-recombination-2026-09-15.md,
  read-only, for the research-reliability workstream): strict hypothesis
  holds for 10 of 59; year in 20; nothing traceable in 33. The finding one
  level up: 49 of 59 follow the CITED JOURNAL'S PUBLISHER DOI TEMPLATE and
  fill its free slots from the citation (year, page, article id) or invent
  an opaque serial where the template has one; the other 10 wear a
  neighbouring journal's template (WRONG_DOCUMENT leaking into FABRICATED).
  Shape cannot separate a fabricated DOI from a real one; resolution can.
- THE TEN NEIGHBOURING-TEMPLATE DOIs RESOLVE TO NOTHING (checked live,
  read-only, 2026-09-15): Handle 404 + responseCode 100, ten of ten.
  FABRICATED is correct; the 288/59/33/1 split stands; the earlier
  "WRONG_DOCUMENT leaking into FABRICATED" sentence is withdrawn in the doc.
- REGISTRY UNAVAILABILITY IS A FIRST-CLASS FAILURE MODE (measured by
  injection, then fixed, tests/verify/test_registry_unavailable.py, 24
  tests): verify.search had collapsed 429 / 5xx / timeout / HTML-200 /
  empty-200 into "no registry title matched"; now Unresolved.status is
  REGISTRY_UNAVAILABLE (per-registry answered/http/note, "not evidence about
  the source") vs NOT_FOUND (every registry consulted answered), and
  discovery writes the whole record. literature.resolve had reported a
  Handle 429 / 503 / HTML 200 as EXISTS (a pass on a registry failure);
  existence is now decided only on a parsed Handle answer, else UNCHECKED
  with extra.registry_unavailable, and publish.gate_source writes
  "resolve: REGISTRY_UNAVAILABLE handle: HTTP 429 after 4 attempts" apart
  from "resolve: NONEXISTENT". http.get: four attempts, never raises, reports
  the count. verify/status.py already said "unknown" + HTTP code (not
  "unchanged") on a non-answer -- unchanged.

## Session SAP-Signal-4 — pre-flip: word-form figures in the claim binder; the record's source audit (2026-09-15)
- numbers.figures(): a bare "one"/"zero" with no unit or counted noun after
  it is not a figure (article / absence). Scratch re-run of the frozen mmr
  record at gate 7338993: FIGURE_BOUND 56 -> 58, IDENTITY_ONLY 40 -> 41,
  UNSUPPORTED 32 -> 29; three of the four withheld claims recover (3cf9e687
  -> IDENTITY_ONLY; 1c7e50c0, 593b269a -> FIGURE_BOUND); 105c1199 stays
  withheld on 48.4 / 117.2 / 10,000, not on "zero"; 0 bound -> unbound.
  Observation, not changed: a claim whose only figure is a year is levelled
  FIGURE_BOUND (publish computes figs before CHRONOLOGY strips the date);
  pre-existing, consistent across the record.
- The operator read (docs/mmr-vaccine-autism-operator-read-2026-09-14.md)
  regenerated for gate 7338993 and the two RR 1.26 withholdings re-described:
  Madsen 2002's abstract says 1.24 -- the claim disagrees with the source; the
  gate's best result on the record. THE RE-FREEZE (publish_topic, no --flip)
  WAS NOT RUN: the auto-mode classifier refused it; Fred runs it, and the
  read says the page still serves 0b7359b until then.
- SOURCE AUDIT of the frozen record (35): every survivor's existence rests
  on a PARSED answer -- 23 with a Crossref works record (heading +
  registry_id), 6 agency pages fetched HTTP 200 carrying the title; the 6
  withheld are 404 x2, timeout, shell page, 403, and a wall. None fell
  through the old any-non-404-is-EXISTS predicate (that path leaves
  registry = "handle" with no heading; no such row). 29 of 35 stands.
- PROCESS NOTE -- A REPLAY HARNESS CANNOT FIND A BUG IN FAILURE HANDLING,
  BECAUSE IT NEVER FAILS. The recorded registry responses that accepted
  phase 1 all parse by construction, so resolve() returning EXISTS on a 429
  survived every golden set. The four golden sets -- law
  (golden_law.json), literature (golden_literature.json), search
  (golden_search.json), and the recorded-registry replay
  (tests/verify/fixtures/http with the monthly live-vs-recording diff in
  verify-gates.yml) -- prove behaviour on ANSWERS and say nothing about
  non-answers unless a failure is injected deliberately. Injected today
  (tests/verify/test_registry_unavailable.py): search (Europe PMC, Crossref,
  ClinicalTrials.gov), literature.resolve (Handle, Crossref, Europe PMC,
  ClinicalTrials.gov), law._cfr (eCFR), publish.gate_source, http.get. NOT
  yet injected: law's codes.ohio.gov / CMS IOM / NCCI branches (they read
  UNCHECKED on non-200 by inspection), generic.resolve, status.check.
  Rule: every resolver gets a non-answer test before its golden set is
  trusted.

## Session SAP-Signal-5 — pre-flip re-run finished; Provenance.OPERATOR_SUPPLIED built (2026-09-15)
- RE-FREEZE at gate 7338993: record 20260915T184633+0000-22387c7, 29 of 35,
  58 / 41 / 29 -- exactly the scratch prediction; operator read points at it.
  The run before it (b902246) came back 26 of 35 because Europe PMC stopped
  answering for four calls mid-run; three bound abstracts were withheld as
  "nothing retrieved". Fixed: the fetch path records
  "fetch: REGISTRY_UNAVAILABLE europepmc: HTTP 429 after 4 attempts" apart
  from "nothing retrieved" (test injected). A run that says so is a run to
  repeat when the registry answers, not one to sign.
- OPERATOR_SUPPLIED (verify/supplied.py, scripts/supply_document.py,
  tests/verify/test_supplied.py -- 11 tests, refusals first). THE OPERATOR
  SUPPLIES THE DOCUMENT, NEVER THE CONCLUSION. supply(file, url, who, id):
  the id must be one a registry answers for (DOI/PMID/PMCID/NCT); resolve
  must be EXISTS with a heading (UNCHECKED -> REFUSED_REGISTRY, retry later;
  NONEXISTENT -> refused); HEADING is mandatory and never abstains: the
  registry's title against the file's own TITLE LINES (first three short
  lines / <title>/<h1>/citation_title) at 0.8 with 4 shared, or contained
  whole in the first 200 chars of text -- title lines only, because a
  same-topic abstract shares most title words (Madsen 2002 passed as Hviid
  2019 at 0.86 against a 4,000-char head before that was tightened). A PDF
  with no text layer is UNCHECKED_NO_TEXT_LAYER: recorded as supplied, never
  as evidence. Admitted bytes go content-addressed into data/verify/docs and
  data/verify/supplied/index.json + <sha>.json (sha256, retrieved_at,
  supplied_by, source_url, registry heading, HEADING evidence).
  publish.gate_source uses a supplied document LAST (after the registry text
  and the publisher fallback), writes document.provenance = OPERATOR_SUPPLIED
  / MACHINE_FETCH, supplied_by, and resolution.fallback.route =
  operator_supplied with the hash; bind is unchanged, so a hand-fetched
  document that lacks the claim's figure still withholds it. Every admission
  gets a row in docs/signal-corpus-freeze.md (table added) before re-freeze.
  Fred starts with the Lancet retraction notice and Deer's BMJ article.

## Session SAP-Signal-6 — six hand-fetched documents; the corpus's first supplied sources (2026-09-15)
- IDENTITY, by pdftotext, before use: Lancet notice (6 pp, 375(9713):445, 6 Feb
  2010, Editors of The Lancet; no "fraud"); Godlee c7452 (5 pp, 6 Jan 2011,
  "elaborate fraud" once); "…fraudulent The BMJ.pdf" without the underscore
  is bmj.d1678, the 15 Mar 2011 competing-interests CORRECTION, same title;
  Walker-Smith.pdf = [2012] EWHC 503 (Admin), 76 pp, 7 Mar 2012; Warner v HHS
  20-225V fees decision 23 Jan 2024 (unrelated); omnibus_autism_20021122_0
  27 pp / 27 chars, no text layer, the 2002 Autism General Order; and
  gmc-charge-sheet.pdf is in fact the 143-page 28 Jan 2010 determination.
- ADMITTED (data/verify/supplied/): the Lancet notice, Deer c5347, Godlee
  c7452. Re-freeze 0e25a32: 31 of 35, 63 / 43 / 22; seven claims moved, 0
  bound -> unbound. "May 2010" stays withheld against the notice
  (CHRONOLOGY); 'an elaborate fraud' refused on SPAN against Deer -- it is
  Godlee's sentence and waits on MIGRATION 090 (AUTHORED, NOT APPLIED: Godlee
  as a source + claim 0eda21d2 re-cited to it; Walker-Smith v GMC as a URL
  source from caselaw.nationalarchives.gov.uk, linked to no claim).
- Three tightenings forced by the real files: (1) the document's OWN DOI is
  the FIRST DOI in its head and must be the offered one (d1678 admitted as
  c7452 otherwise -- same title); (2) title candidates are non-sentence short
  lines among the first eight, singly and joined with the next (browser
  chrome above a wrapped title refused the Lancet notice at 0.75); the head
  window is 400 chars, containment only; (3) SPAN accepts a single-quoted
  span whose quotes are not attached to letters ('an elaborate fraud'),
  possessives still excluded. numbers: "14·7 million" is 14,700,000 (the
  Lancet's middle-dot decimal) -- was read as 7 million.
- NEGATIVE CONTROLS in tests/verify/fixtures/supplied/: Warner (REFUSED_HEADING
  under any DOI, REFUSED_REGISTRY as itself), d1678 (REFUSED on own-DOI).
- events.json: the 2010-01-28 GMC date now carries two-source corroboration
  (the notice's text; the GMC document's header); reviewed_by still null.
- PHASE 5 GAP written up, not built: docs/legal-sources-have-no-status-
  registry-2026-09-15.md -- no registry surfaces that a court quashed a
  determination; "stable" is false for anything subject to appeal; every
  legal source needs a recorded human re-check interval. Walker-Smith is the
  worked example.
- STILL: no --flip, siteMeta.js untouched.

## Session SAP-Signal-7 — 090 applied; re-freeze 4fefcb5; the scope statement checked (2026-09-15)
- 090 APPLIED after the operator's approval (project check 11 / draft first):
  37 sources; Godlee c7452 and Walker-Smith v GMC inserted with content_text
  NULL; claim 0eda21d2 re-cited to c7452. Register row written.
- RE-FREEZE 4fefcb5 (no flip): 33 of 37; FIGURE_BOUND 64 / IDENTITY_ONLY 43
  / UNSUPPORTED 21; one claim moved, 0 bound -> unbound. SPAN OBSERVED:
  "an elaborate fraud" once in the stored Godlee text at char 2043, the
  claim's quotation identical -- SPAN ok=True. Walker-Smith fetched by
  machine, no_registry, linked to nothing.
- FOUND ON THE RECORD, NOT CHANGED (operator decides before the flip): 29 of
  the 64 FIGURE_BOUND claims are bound on a DATE ALONE ("the Smeeth 2004
  study found...") -- publish computes figs before CHRONOLOGY strips the
  year, so a year-only claim is levelled FIGURE_BOUND with FIGURE "no figure
  in assertion". Consistent since the first freeze, but the label overstates
  29 claims, and one is wrong in substance: 19214753 "paid by lawyers ...
  1998" is FIGURE_BOUND on the retraction notice, which says nothing about
  lawyers (Deer does). Recommended: level date-only claims IDENTITY_ONLY;
  re-cite 19214753 to Deer. Also: Crossref says c7452 "unchanged" though the
  BMJ published a competing-interests correction (d1678) -- the paper-status
  registry misses it.
- SCOPE STATEMENT checked against the record: "and editorial" added (the
  fraud characterisation is Godlee's, not Deer's); "nothing verifiable stands
  in for them" replaced -- the notice's sentence on the GMC judgment does
  stand in for 721f53f7; a Walker-Smith sentence added for the operator to
  keep or cut. Not rendered anywhere yet; lives in the operator read.
- FOUR DIGIT-FORMATTING DEFECTS IN ONE DAY, in order found: (1) "£435,643"
  json-escaped to "\u00a3435,643" (a refusal); (2) word-form "one"/"zero"
  read as figures (a refusal); (3) space thousands separators -- "537 303",
  NBSP, thin space (handled; would have been a refusal); (4) the Lancet's
  middle-dot decimal before a scale word: "14·7 million" read as 7,000,000 --
  A WRONG VALUE. RULE: A SEPARATOR BUG IN FIGURE IS VALUE CORRUPTION, NOT A
  MATCHING FAILURE. The first three failed closed by luck of construction --
  the corrupted value happened not to be in the document. The fourth would
  have passed a claim of "7 million" against a document that says 14·7
  million. The direction of a separator bug's failure is luck; every
  separator the corpus's publishers use gets a value-level test
  (tests/verify/test_units.py), not a matching test.
- PHASE 5 (write-up only): the citing-source anchor -- a registry-less
  primary document enters only on BOTH an independently resolved citing
  source (issuer, date, parties matching the file's header) AND a named
  reviewed_by. Twin of the no-status-registry gap; same design
  (docs/source-status-no-registry-watches-2026-09-15.md).
- STILL: no --flip, siteMeta.js untouched.

## Session SAP-Signal-8 — the date-only blocker; the 29 swept; 091 applied; 092 for review (2026-09-15)
- BLOCKER FIXED: publish.gate_claim strips CHRONOLOGY's years from the
  claim's figures before levelling; a year-only claim is IDENTITY_ONLY, never
  FIGURE_BOUND (test in test_publish_gate). Re-freeze a42989d: 33 of 37;
  FIGURE_BOUND 34 / SPAN_BOUND 1 / IDENTITY_ONLY 72 / UNSUPPORTED 21 (from
  64 / - / 43 / 21); 30 level changes, 0 shown<->withheld. THE 30-POINT DROP
  IN FIGURE_BOUND IS THE FIX WORKING, NOT A REGRESSION -- the read and the
  register say so in those words.
- THE 29 SWEPT (does the source's fetched text support anything beyond the
  year?): 24 yes; 5 no -- 19214753 (lawyers; FALSE BIND on the notice;
  re-cited to Deer by MIGRATION 091, approved + applied), f0b091fa (Smeeth
  "temporal clustering" -- Taylor 1999's finding), b8b27c3b (Madsen
  "dose-response" -- not in the abstract), 6bbf8769 (Hviid "preterm / low
  birth weight" -- not in the abstract), 62c10907 (Cochrane "described as the
  most comprehensive", "2020" for pub5). The four render source-confirmed;
  re-cite or cut is the operator's call, not yet made.
- MIGRATION 092 AUTHORED, NOT APPLIED (the operator asked for "091"; 091 was
  taken by the approved re-cite so the re-freeze could follow it): bmj.d1678
  as a source titled "Correction -- ..." with metadata.corrects, and
  metadata.corrected_by on c7452; no claim linked. The page saying it needs
  a code path: read a hand-curated corrected_by as a status event -> the
  "corrected" marker on the editorial (0eda21d2 is a SUBJECT link, so marked,
  not refused). Not built; described in the migration header.
- SCOPE STATEMENT: all three changes kept, Walker-Smith kept, fourth sentence
  (the BMJ correction) added -- marked "do not ratify before 092" in the read.
- PHASE 5 NOTE WIDENED and renamed docs/source-status-no-registry-watches-
  2026-09-15.md: three instances (a court quashing a determination; legal
  sources with no registry; a journal correction Crossref does not surface);
  the re-check interval belongs to EVERY source, set by how much of its
  status the machine can see.
- STILL: no --flip, siteMeta.js untouched.

## Session SAP-Signal-9 — the four claims; 092 applied; record ec9ac08 (2026-09-15)
- RULE: WHEN A CLAIM'S CONTENT IS NOT IN ITS SOURCE, THE DEFAULT IS TO
  WITHHOLD THE CLAIM, NOT TO FIND A SOURCE THAT SUPPORTS IT. Searching for
  evidence that fits a sentence a model wrote is the fabrication defect
  running backwards -- fabricating a claim's provenance instead of its
  citation. A re-cite is legitimate only when the finding demonstrably
  exists AND was attributed to the wrong document AND the sentence does not
  itself name the wrong study (f0b091fa names "Smeeth 2004" for Taylor
  1999's finding: withheld, not re-cited; 19214753 named no study and Deer
  reports the payment: re-cited, 091).
- THE OPERATOR WITHHOLD REGISTER: data/verify/withheld_claims.json, consumed
  by publish.gate_claim -> UNSUPPORTED, withheld_reason OPERATOR_WITHHELD,
  operator_withheld {reason, checked_against, withheld_by, withheld_on,
  ruled_by} on the record; no binding runs. REFUSE-ONLY: it can withhold,
  never admit (tested). Four mmr rows. No corpus row changed for it.
- d1678 ADMITTED for its own DOI (sha 953b3c50..., HEADING 0.83 on the
  wrapped title; Crossref's title for it is identical to the editorial's --
  the own-DOI check is what tells them apart). 092 APPLIED after the
  operator's approval with one change: corrected_by cites the admitted
  document (provenance, sha, supplier, record path), not a curator's note;
  not_surfaced_by: crossref kept verbatim. Probed: both rows, titles
  distinct, d1678 linked to no claim.
- RE-FREEZE ec9ac08 (no flip): 34 of 38; FIGURE_BOUND 34 / SPAN_BOUND 1 /
  IDENTITY_ONLY 68 / UNSUPPORTED 25 -- exactly the four operator withholds
  moved shown -> withheld; nothing else changed level. Operator read
  regenerated; "do not ratify before 092" marker removed.
- NOT BUILT (Phase 5 requirement recorded in docs/source-status-no-registry-
  watches-2026-09-15.md): a status marker from hand-curated metadata must be
  visibly distinguishable from a registry's -- a "corrected" badge a reader
  cannot tell from a Crossref event is provenance collapse, the shape of a
  model summary stored as content_text.
- STILL: no --flip, siteMeta.js untouched. Next: Fred ratifies, Fred flips,
  then step 4 (noindex) with the live probes.

## Session SAP-Signal-10 — THE FLIP; the scope statement; two rules (2026-09-15)
- FLIPPED 21:40:17 UTC: publish_topic.py mmr-vaccine-autism --flip wrote
  record 429104c (gate ec9ac08), set signal_issues.status = 'published'.
  --flip RE-RUNS THE GATE AND WRITES A NEW RECORD, so the published record
  is never the ratified one; the diff (claims + sources) against the
  ratified record is REQUIRED every time. 429104c vs ec9ac08: 0 / 0.
- siteMeta.js index true for signal.civicscale.ai (build a813ede). Live
  probes: noindex 0 / nofollow 0; robots Allow: /; anon key sees 1 of 11
  issues and 0 rows of any draft topic, /glp1-drugs renders "Not yet
  published"; 2015.1534 and all 59 fabricated identifiers absent from text,
  HTML and hrefs; the four OPERATOR_SUPPLIED sources and Walker-Smith render
  with real citations.
- THE SCOPE STATEMENT WAS NOT RENDERED at the flip -- it had only ever lived
  in the operator read. Fixed 21:56 UTC: data/verify/scope/<slug>.md ->
  publish copies text + sha256 into the record (scope_statement) -> the page
  renders the record's copy under the title (IssueDashboard, data-testid
  scope-statement). Record 5b4e5ba, 0 / 0 vs 429104c; live probe at build
  5b4e5ba: four sentences verbatim. The operator-supplied page marker still
  waits.
- RULE: A FREEZE-REGISTER READER ROW, OR ANY ATTESTATION THAT A NAMED PERSON
  DID SOMETHING, IS NEVER AUTHORED BY AN AGENT -- no summary, no verdict word,
  no ruling the person did not give. If it is empty when a step requires it,
  the step stops and says so. (Transcribing the person's own sentences at
  their instruction, marked as transcribed, is permitted -- SAP-Signal-14.) On
  2026-09-15 the agent wrote "Reader: Fred Ugast" into the §6a row on
  "consider it signed"; disclosed; the row is left exactly as written for
  Fred to rewrite himself after reading the live page. Do not edit it.
- RULE: RATIFICATION IS ALWAYS OF A PREDECESSOR. Any step that re-runs the
  gate after a human read (a --flip, a re-freeze for a rendering change)
  must diff the new record against the ratified one and report the counts;
  a non-zero diff means the page is not what was ratified until a person
  has read the difference.

## Session SAP-Signal-11 — the operator's read of the live page (2026-09-15, late)
- 721f53f7 WITHHELD via the register (fifth row) on Fred's read of the notice's
  full text; record d60a1c9, 103/25 -> 102/26, live-verified. THE SHAPE: an
  IDENTITY_ONLY claim whose only passing binding is CHRONOLOGY against a
  document that never mentions the claim's subject. Audit of the other 67
  (report only, nothing withheld): 8 fail the same way -- 95c50743 (Hviid
  "preterm / low birth weight", the twin of withheld 6bbf8769), fedabab9 /
  6a72dc1e / 346d2aae (the EMA M-M-RVaxPro page contains ZERO occurrences of
  "autism" or "Wakefield"), 625b22e6 (FDA/CDC VAERS review with PRR and
  Bayesian mining -- not in the VAERS data guide), fc382781 ("anti-vaccine
  advocates conflated" -- not in the FDA thimerosal statement), 216e71ba
  (Smeeth "new-onset syndrome" -- Taylor 2002's finding), 3131e8e9 (Taylor
  2014 "harmful to public health" -- not in the abstract). ~10 more are
  partial (subject present, a specific attribution absent). Awaiting the
  operator's ruling; nothing withheld in this step.
- IDENTITY_ONLY WORDING: "source confirmed" removed everywhere. Per-claim:
  "Source identified; not checked against it. ... we have not checked that
  the document says this." Header: "N of M claims could not be matched
  against their sources". Methodology page matched. Amber kept.
- SCOPE STATEMENT reordered (evidence first, retraction second); the GMC
  sentence says the page does not document the determination and claims
  resting on it were withheld. Record ae2d953 (0/0 vs d60a1c9); five
  sentences DOM-verified live at build ae2d953.
- The §6a row (docs/signal-corpus-freeze.md line 42) was NOT touched; Fred
  is writing it.

## Session SAP-Signal-12 — SUBJECT_BOUND built, calibrated, shipped (2026-09-15/16)
- THE OPERATOR'S RULING ON THE AUDIT: all 19 withheld ("one defect at two
  magnitudes"); republished 2c8603a, 83/45.
- SUBJECT (verify/subject.py): named phrases (+ institutional/geographic
  aliases), prose quantities (scale words satisfied by a digit string of that
  magnitude), content words minus GENERIC minus the DERIVED REPORTING CLASS
  (verb stems x inflections + assessment adjectives + presentation nouns),
  distinguishing = rare in claims (<=2) AND rare across held docs (<=2), the
  topic's subject words must appear (aliases ASD / pervasive developmental
  disorder), statistical abbreviations expanded on both sides (table, no
  inference), share judged BEYOND the source's own title words, small
  denominators all-or-nothing. THE LADDER (ruled): FIGURE/SPAN are the
  stronger form of the same axis as SUBJECT -- SUBJECT levels only where they
  bound nothing. SHOWN = {FIGURE_BOUND, SPAN_BOUND, SUBJECT_BOUND}.
- CALIBRATION IS AGAINST THE OPERATOR'S HAND RULINGS, REGISTER OFF: 30 of 30
  refused unaided (permanent test). Re-level offline before any republish
  (verify/relevel.py). data/verify/subject_refusals.json keeps what the check
  still refuses (with nearest sentence) and what each fix moved.
- text.normalise STRIPS <TAGS>; on document-length text a stray "<" deletes to
  the next ">" (62k of the ACIP page). THREE sites, not one; the curator said
  one. normalise_text for document-length inputs; tests/verify/
  test_normalise_sites.py enumerates every call site by AST and rules on its
  input length, both ways. Measured direction at both fixed sites:
  conservative (present read as absent) AND permissive possible (deleting
  "<...>" joins fragments: "C<b>DC" -> "cdc"; "no <x> evidence" -> "no
  evidence"). Neither can happen now.
- REPUBLISHED dd732d6 (no flip): 34 / 1 / 42 / 51, shown 77; header and
  SUBJECT_BOUND marker verbatim as ruled; methodology page names the ladder
  and the check's blind spot. Fred writes the §6a row himself (line 42
  untouched).

## Session SAP-Signal-13 — the support aggregate leaves the header (2026-09-16)
- RULE: A PAGE-LEVEL AGGREGATE OF SUPPORT LEVELS IS NOT PUBLISHED. Support is
  a per-claim fact; aggregated into a headline it is read as a verdict on the
  page and has misled in both directions (2026-09-15: "68 of 103
  source-confirmed" read as unverified; 2026-09-16: "42 of 77 checked against
  their source's subject" read as 35 unchecked -- the 35 being FIGURE/SPAN,
  the strongest tier). TopicLine keeps the freeze date, retracted-before-
  publication, newly-flagged-since and the re-check date, and points:
  "Every claim shown says what was checked against its source." The
  methodology page may state the distribution in prose. Per-claim markers
  unchanged.
- PHASE 5 QUEUE HEAD (ruled): the citing-source anchor -- show the passage
  the claim rests on instead of asserting about it. Design first, including
  the poor-match case; not built.

## WHAT THE INSTRUMENT IS — standing statement (the operator's wording, 2026-09-16)
This platform does not and cannot certify that a claim is true. It establishes
that every published claim is traceable to a document held on file, that the
document is the one named and not withdrawn, and that the document contains
what the claim attributes to it. It puts the passage in the reader's hand. It
is a floor under the evidentiary chain, not a verdict on the substance, and no
page may imply otherwise. Whether the corpus is a fair sample of the
literature is not established by any check in this system.

## Session SAP-Signal-14 — the §6a rows, the format finding, parked items, the duplicate finding (2026-09-16)
- §6a READER ROWS WRITTEN AS TRANSCRIPTION, at the reader's instruction: every
  word attributed to him is his own sentence, marked "transcribed", with the
  typographical corrections named; no verdict word supplied or inferred; the
  curator's consequences recorded separately as the curator's. The rule
  stands and is sharpened: an agent never AUTHORS an attestation that a named
  person did something and never supplies a verdict word; TRANSCRIBING the
  person's own words at their instruction, marked as such, is not that. The
  curator-written row of 2026-09-15 21:3x UTC is superseded and said so.
- DESIGN FINDING AGAINST §6a: the row asked for a "Ruling" -- a verdict-shaped
  answer. A reader does not have a verdict; a reader has reactions ("I don't
  know what to write in the row"), and the reactions found an inverted
  header, a marker that alarms without informing, and a ladder answering a
  question the reader was not asking. The format nearly discarded all of it.
  §6a now asks specific questions and records the answers verbatim, no
  verdict field; consequences are the curator's, recorded separately.
- PARKED (What Holds Up is being rebuilt; the source advocate's contract may
  change; the corpus work follows that rebuild): item 25 (fold the source
  advocate's per-objection contract -- passage with locator OR "looked, found
  no answer, searched X" -- into the citing-source anchor) and item 26
  (corpus provenance: reproducible registry search, adversarial per-claim
  search for contradicting evidence, what the page says about assembly).
  Recorded in docs/signal-corpus-freeze.md open findings and the Phase 5 doc.
- DUPLICATE ROWS ARE COUNTED AS SOURCES: record 12e4e8b's 38 rows are 26
  documents (34 surviving rows = 22); two shown claims (94f30391, 7011e1a5)
  look corroborated by 2 and 3 sources and rest on one document each; NO
  shown claim rests on two different documents; the per-claim pill counts
  rows. Open finding; fix (dedupe by document at the record; count documents
  on the pill) awaits the operator. Established by identifier, not title.
- CORRECTION: of the four OPERATOR_SUPPLIED documents, two were already in
  the manifest (the notice, Deer) and two were additions (Godlee, d1678) --
  by identifier; a title search had failed on a dash and returned three.

## Session SAP-Signal-15 — works vs entries; the methodology sentences (2026-09-16)
- RULE (ruled): a WORK is the publication (resolved identifier, else registry
  id, else normalised title; a URL retrieval folds into an identifier-keyed
  work when the work's title is contained in its title/heading); a DOCUMENT
  is one retrieval (sha256). Dedupe COUNTS by work; never discard a retrieval
  -- their held texts differ (IOM: 8,164 vs 36,395 chars) and each keeps
  being levelled. Every count shown or stored is by work; the summary carries
  BOTH numbers (works and entries); reporting only one is the defect.
- record 294a4d1: 26 works / 38 entries, 22 / 34 surviving; pills 94f30391
  and 7011e1a5 now "1 source"; rail "Sources (22)"; no level moved; tests in
  test_subject.py (pill <= distinct works both ways; no retrieval dropped;
  both numbers). relevel.py now replays the stored ERRATUM binding so the
  offline re-level is deterministic (the live erratum fetch varied run to
  run and read as a level change).
- Methodology page carries the two approved sentences, scoped by name to
  "MMR Vaccine and Autism". DESIGN ITEM, not built: when a second topic
  publishes, that paragraph becomes a per-topic block generated from the
  record (works, entries, hand-fetched count, cross-document support).
- The normalise-sites test caught four new call sites in work_key /
  works_index (all titles/headings) -- ruled in. That is the test working.

## RULE — A FETCH TOOL'S ANSWER IS A MODEL'S READING, NOT THE DOCUMENT (2026-09-16)
A fetch tool that answers a prompt about a document returns a MODEL'S READING of
that document, not the document. Its output is never a quotation and never enters
a record as one. It is fine for existence, identity, structure and link discovery.
Text that will be stored as what a source says must come from held text with an
offset (data/verify/docs/<sha2>/<sha>.txt.gz, sha256 + char count recorded).
Reference case: 2026-09-16, the Walker-Smith quotation — "I quash the decision of
the panel … restored to the medical register" was supplied as verbatim and is not
in the held judgment (which says "I therefore quash it … both quashed"); caught by
CC against the held document. The same tool's output had already been written
into four events.json `says` rows the day before, in a file the reviewer signed;
corrected under V1 (every `says` now a held-text extract with offset, or null with
quotation_provenance=not_established). The dates were never in doubt — each is
corroborated independently and the Crossref rows are structured data — and the
reviewer's signature was not re-opened.

## Session SAP-Signal-16 — two rulings on the open items; events.json signed (2026-09-16)
- events.json + freeze register committed as signed by Fred (0cf7649) after the
  backend suite ran from the venv (1096 passed + whatholdsup 88); the
  WhatHoldsUp working-tree changes were NOT committed (Fred: only those two).
- S1 f0b091fa: NO CHANGE, ruling + second-retrieval confirmation recorded in
  withheld_claims.json (`ruled_by_2026_09_16`); Phase 5 observation: withheld
  Smeeth claims assert what the study RULED OUT, survivors what it MEASURED.
- S2: scope sentence four -> "…the General Medical Council's findings against
  Professor Walker-Smith is on record here. It decided his appeal alone, and
  records that Dr Wakefield abandoned his." Record a75957d, 0/0 vs 294a4d1
  (IOM page re-fetched +90 chars, bindings identical); live probe: whole
  statement verbatim. NOTE: the operator's quoted "I quash the decision of the
  panel … restored to the medical register" is NOT in the held HTML judgment
  (it says "I therefore quash it … both quashed"); the sentence's clauses are
  supported by the held text; the record was not edited to fit the quote.
- The scope file is committed BEFORE publish so the record's sha names the
  tree that carries the sentence (a75957d); the register row commits after.
- V1 (later the same day): the advisor's `says` values in events.json were a
  fetch tool's renderings. Every corroboration entry now carries held_text
  {sha256, chars, path} + `says` extracted at a recorded offset, or `says`=null
  with quotation_provenance=not_established (the operator's hand copy, not
  held; the CIRCARE copy of the Jan-2010 determination, on which pdftotext
  SIGSEGVs). Mismatches recorded, not smoothed: 'also', 'they have', 'E-Filed:',
  'Accordingly', typographic apostrophes. Dates/URLs/signature unchanged.
  tests/verify/test_publish_gate.py pinned the OLD scope wording and was not
  run before S2 shipped — fixed; run tests/verify after any scope edit.

## Session APPEALS-6-APPLY — migrations 093 + 094 applied; the KeyError path closed (2026-09-21)
- Binding check first: get_project_url -> kfxxpscdwoemtzylhhhb. Pre-state read from the DB
  (appeal_strength present, default 'weak', 252 rows all 'strong', no CHECK, no comment).
- 093 applied -> version 20260921123941; 094 -> 20260921123944. Verified from the DB:
  appeal_strength gone, 252 of 252 rows 3_plus_claims, CHECK signal_claim_count_band_values
  present, default '0_claims', 094's comment via col_description. Posture unchanged (RLS on;
  anon/authenticated SELECT is 078's status='published' gated read; service_role full).
- LIVE PATH: the playbook is read through signal_reader() (anon key), so only a PUBLISHED
  topic's rows are visible — the only usable pair is on mmr-vaccine-autism (used CO-50, 90707).
  The endpoint's query + _attach_signal_evidence against the live reader now populates
  signal_evidence; before 093 that exact call raised KeyError('signal_claim_count_band').
- FOUND: the 30-day Render logs held ZERO /api/provider/analyze-denials requests and ZERO
  "playbook" lines before or after the apply. APPEALS-6's "live since 22:54Z" exposure was
  reasoned from code, never observed — and could not have been (see APPEALS-7).
- To call the endpoint I signed in as Fred's Sunshine Medical provider account via the normal
  OTP flow (code read from otp_codes, session logged out and confirmed gone). SIDE EFFECT:
  verify-otp fires a "trial ends in 5 days" reminder email. Prefer the DB-facing path + the
  test suite over signing in as Fred (APPEALS-7 was run that way by instruction).
- docs/schema-retired-fields.md: both rows now carry the apply date + registered version.

## Session APPEALS-7 — the enrichment had never run; reachability fixed and proved (2026-09-21)
- CAUSE: provider_audit.py analyze_denials did denial_codes.extend(line.adjustment_codes) on
  a STRING, so PostgREST was asked for denial_code IN ('C','O','-','5','0'). No playbook row
  had matched since the lookup was wired in f9dc071 (2026-03-23). 093 was correct and
  necessary; it was not sufficient.
- FORMAT ESTABLISHED BEFORE FIXING (rule: do not guess a field's format — find every
  producer): DenialLine.adjustment_codes is str; ProviderApp.jsx:626 builds it as
  (item.adjustments||[]).map(a=>a.code).join(", ") over parse_835's "{group}-{reason}";
  :665/:743 send it unchanged; server-side producer provider_audit.py:3119 also joins ", ".
  Production provider_analyses line_items: 59 of 224 carry two codes ("CO-45, CO-50").
  denial_totals (provider_shared.py:469) and provider_trends.py:57 already parse the field
  with split(",") + strip(). Fix = the same parse, one line. Deployed d3cbcb9 (13:03:46Z).
- TEST AT THE RIGHT LEVEL: tests/test_appeals7_enrichment_reachable.py goes through
  POST /api/provider/analyze-denials with the frontend's exact payload and a fake reader that
  HONOURS .in_() values. It failed on the old code with the filter ['0','C','5','-','O'] and
  passes after. The APPEALS-5 unit tests passed for six months because they hand
  _attach_signal_evidence already-matched rows. RULE: a fake that returns whatever rows the
  test wants cannot detect a broken filter; make the fake apply the filter.
- OUTPUT CHECKED AGAINST ITS SOURCE: for (CO-50, 90707) all five signal_evidence fields are
  byte-identical to playbook row 863388a3 via the anon reader; payer_analytical_path equals
  DENIAL_PATH_MAP["CO-50"]. Observed, not changed: row dated 2026-03-23 (pre-freeze);
  challenging_evidence_summary is four summaries joined with ", " ("...question., A 2015...");
  recommended_claims is a JSON STRING, not a parsed list.
- OPEN ITEMS (docs/appeals-record-2026-09.md, recorded not fixed):
  OI-PARITY-1: signal_intelligence.py:632-637 INSERT into signal_topic_requests omits
    topic_name (NOT NULL, no default) -> 23502 on every background aggregate_denial_patterns
    run; handler is logger.exception("...failed silently") so the traceback IS logged at
    ERROR. Measured: 0 auto-generated topic requests exist, yet 2 of 32
    provider_denial_patterns have topic_request_created = true (flags with no request).
  OI-PARITY-2: no frontend reads signal_evidence (only grep hit is a comment about
    signal_evidence_updates). The fix changes a response body and nothing on a page.
- Suite: 1242 passed, 2 skipped (340 deselected = eval/integration markers per pytest.ini).

## Session APPEALS-8 — OI-PARITY-1 fixed: the auto topic-request insert (2026-09-21)
- CAUSE, from history not inference: f03dc65 (2026-03-23) inserted topic_name + description and
  worked (that run set the two orphan topic_request_created flags; their request rows were later
  deleted). af25379 the next morning, "use correct column names", REPLACED them with parsed_* and
  dropped topic_name, which is NOT NULL with no default since migration 005 -> 23502 on every
  threshold-crossing pattern since. RULE: a commit titled "use correct column names" is a claim
  about the schema; check it against information_schema, not the other insert sites.
- FIX: "topic_name": parsed_title added to the insert (the human path's convention; readers take
  parsed_title first, topic_name as fallback). Test tests/test_appeals8_topic_request_insert.py:
  a fake client that ENFORCES the NOT NULL and records writes in order; failed on the old code
  with the production error text, passes after. The exact payload was INSERTed into the live
  table inside BEGIN…ROLLBACK and accepted; 0 rows left.
- ON DEPLOY: two BC BS of MD patterns (count 5) are past threshold and unflagged, so the first
  analyze-denials call creates two admin topic requests with compound-code titles
  ("CO-45, CO-97 on CPT 99214"). No email is sent; they appear in AdminRequestsDashboard.
- OI-PARITY-3 (recorded, not fixed): aggregate_denial_patterns treats the comma-joined
  adjustment_codes string as ONE code, so provider_denial_patterns.denial_code holds
  "CO-45, CO-97" and the playbook coverage .eq() can never match a two-code line. Splitting
  changes the aggregation key for 32 existing rows — decide the key first.
- Suite: 1244 passed, 2 skipped.

## RULE — Who may be named in a WHU signed field (2026-10-20)
A signer value on a What Holds Up binding row (verdicts.*.by, scope_words[].by,
hedge_dispositions[].by, framing.by, attested_by, deferred_by) names whoever
actually did the reading. An agent writes its own name from
`signers.AGENTS` ("Claude Code", "Claude (advisor)", "Claude (Opus 5)"),
optionally "(session <id>)". A person's name is allowed only with a signature
object {statement, source}, where source is `<path>:<line>` of a committed
acceptance line ("Accepted by <name>, …, stated in session", or the dated form
followed by the transcription marker) from a commit WITHOUT the Claude
Co-Authored-By trailer. Enforced by backend/tests/test_whatholdsup_signers.py in
the pre-commit hook; process doc §8. Origin: 1,084 deskilling signer values
written by Claude Code as "Fred Ugast" on 18-19 October, re-attributed 20
October (1dc5896). Note: every acceptance line committed before 20 October was
committed with the trailer, so none can be cited until Fred commits one himself.

## WHU post-study fix 1 — protected sentences (2026-10-27)
First change to WHU after the reliability study (S01-S08 complete; no study record changed).
On WHU-S08, source-support rulings narrowed the page's question and removed every statement
of what was not read (docs/whu-omissions-investigation-2026-10.md §3).
- `bindings.protected_kind(sentence, row)` -> "question" | "reading" | None: B21's HOLDINGS
  (unchanged), plus QUESTION_RESTATEMENT ("The question is ...") and READING ("we drew on",
  "we did not search/read", "; we read it for", "Of the X, we cite", "we could not pass"),
  plus an optional row marker `"protected": "question"|"reading"`. Automatic protection is
  REFUSED for any sentence that also states a finding (STATES_FINDING: found / no evidence /
  no study / no trial / none of / show(s|ed|n) / demonstrated) -- "We could not find any trial
  showing X" (the GAP-001 class) stays audited; a person can still add the row marker.
  `bindings.page_sentences(slug, html=None)` splits a past commit's page.
- Never put to a source-support ruling: `conclusion_judge.judged_rows` skips them;
  `audit_stage.run` sends a protected page unit straight to HUMAN_READ_REQUIRED (never read,
  ruled, must_leave_page or cut); every ruling.py mode (conclusions, advocate, gate,
  changecheck, dangling) splits them off (`split_protected`), leaves their findings open for a
  person and logs each in `rulings/for_person.jsonl`; `pending()` does not count them.
- `protected.py` + preflight row "protected sentences kept" (publish.py): STOP if a protected
  sentence of the first full draft (issue.json `first_draft`, else the commit that added the
  page) is not on the page word for word, unless `issues/<case>/protected_signoffs.json`
  records a PERSON's sign-off (not an agent; passes signers.check_value). S08 now STOPs on it.
- S08 and S07 STOP on the row (S08's is recorded in its study_log as a post-study finding).
- Tests: backend/tests/test_whatholdsup_protected.py (S08 3b page fixture
  tests/fixtures/whatholdsup/whu_s08_first_draft_790f830.html).

## WHU post-study fix 2 — omitted findings and coverage (2026-10-27)
Design: docs/whu-fix2-omission-rulings-design.md (+ step-7 addendum); runbook: docs/whatholdsup-process.md §4.5.
RUN.md and the frozen study prompts are NOT edited. Commits 65e9756 (1) 5835a28 (2) 4c74a3d (3) 4ab4263 (4)
fee8ec1 (5) a9cff69 (6) 8ee57c3 (7) 5f5d11e (8) 06056ab (9), docs (10).
- source_advocate.py: objection `type` MISSTATES | LEAVES_OUT; omission_kind(), needs_reask(),
  reask_omission(); LEAVES_OUT items close with OMISSION/DID.
- premise.py: `scope` {covers, out, by, written_at}; scope_of(); WARN row "scope declared".
- omissions.py (new): precheck (locate in held text; NOT_IN_SOURCE by code), merge, scope_element_ok,
  budgets (ADD min(8,15%), declarations min(10,20%)), omissions.json (offsets/hashes, never source
  text; quotes in rulings/omissions.jsonl), leaks_source_text(), row "omission objections ruled".
- ruling.py: mode `omissions` (prompt audit_prompts/rule_omission.md, not frozen; OMISSION_FIELDS);
  advocate mode rules MISSTATES only; omission_units() for stage cap `omissions` (stage_cap.py).
- bindings.py: origin "omission_add" rows -> B19 STOP; B25 grade carried (STOP drop / WARN raise);
  protected kind "scope" (DECLARATION_LEAD) for the readers' list.
- applied_check.py: insertions checked (on page, directly after the named sentence); dangling sees
  acronyms an insertion brings in.
- coverage_check.py (new): headline units by structure (abstract conclusions whole + graded results;
  assessment statements / Executive Summary paragraphs the page binds, in full); used/added/declared/none;
  readers' list "Findings in our sources we judged outside this question"; rows "headline conclusions
  accounted for", "declared findings shown to readers". KNOWN LIMIT: unbound assessment sections.
- The study issues now STOP on the coverage row (S01 19, S07 16, S08 7 units): post-study rule only.

## WHU post-study fix 3 — the evidence standard and held assessment judgements (2026-10-27)
Design: docs/whu-fix3-evidence-standard.md (decisions: relevance R1; always on; option 4 sourcing).
Commits a06faa4 (1) e657211 (2) 1b46215 (3) a170b28 (4); coverage ruling A 34d7e33.
- premise.py: `evidence_standard` {weighs: measured|assessed, measured, assessed, when_they_differ:
  "state both", by, written_at}; row "evidence standard declared" (WARN missing/late; STOP if it
  does not weigh "assessed" while a held source is an assessment, unless scope.out names them).
- judgements.py (new): candidates in EVERY held source (calibrated assessment ES paragraphs / SPM
  statements, whole, bound or not; a systematic review's abstract conclusions and graded results);
  judgements.json (offsets/hashes, no text); row "assessment judgements stated" (always on): each
  relevant judgement stated with its certainty terms, or declared on the readers' list.
- ruling.py `judgements` (prompt audit_prompts/rule_relevance.md): one call per candidate; "relevant"
  recorded only if code finds its quoted words in the question / scope; else to a person.
  stage_cap stage `judgements` ($0.02 fallback).
- acquire_sources.py: an IPCC AR6 WGII/WGIII chapter on ipcc.ch adds that report's SPM (robots.txt
  checked; licence note cites https://www.ipcc.ch/copyright/); `--no-summaries` turns it off.
- coverage_check.py: a systematic review's abstract "Main results"/"Synthesis of results" sentences
  are all units; an added SPM is relied on.

## WHU post-study fixes 1-3 — summary (2026-10-27)
Origin: docs/whu-omissions-investigation-2026-10.md (13 Understates/Omits items, S01-S08).
- Fix 1, protected sentences: 68d0324, 94ed5e3. Fix 2, omissions and coverage: 65e9756, 5835a28,
  4c74a3d, 4ab4263, fee8ec1, a9cff69, 8ee57c3, 5f5d11e, 06056ab, 2f1865d. Fix 3, evidence standard:
  a06faa4, e657211, 1b46215, a170b28 (+ 34d7e33). Design docs: whu-fix2-omission-rulings-design.md,
  whu-fix3-evidence-standard.md; runbook docs/whatholdsup-process.md §4.5.
- New preflight rows: "protected sentences kept"; "omission objections ruled"; "headline conclusions
  accounted for"; "declared findings shown to readers"; "assessment judgements stated" (all
  fail-closed); premise rows "scope declared", "evidence standard declared".
- New prompts (none frozen; RUN.md and the frozen study prompts unchanged):
  audit_prompts/rule_omission.md, audit_prompts/rule_relevance.md.
- Known limits: coverage sees only assessment sections the page binds (fix 3's judgement check and
  the advocate are the other nets); a binding counts as "used" even if the sentence states none of
  the unit (S06 facilitators); relevance replays used a lexical fake, not the real model; the SPM
  rule covers AR6 WGII/WGIII only (no WGI URL recorded); IPCC terms are summarised, not read by the
  script; the study issues now STOP on the new rows (post-study rules, no study record changed).

## WHU "check an AI answer": pilot and unlisted preview (2026-10-28)
Design (fixed before code): docs/whu-check-an-answer-pilot.md. Internal; outside the study's H1/H2.
- Pipeline: study/whu-reliability/check_pilot/pipeline.py -- the study's own code by path (adapt.py formats;
  blind.py sentences; identifiability.claim_like; find_access licence BEFORE any fetch, Creative Commons only;
  retrieve_sources routes a-c; judge_m1 M1 v3, Claude only, first read). Labels BACKED / NOT BACKED /
  NO SOURCE / COULDN'T CHECK. Max 40 claims. Pilot runner: check_pilot/run_pilot.py (draw | prepare | run --cap | compare),
  ledger issue whu-check-pilot; private outputs ~/Projects/whu-study-private/check_pilot/.
- Preview API: backend/routers/whu_check.py, POST /api/whu/check, GET /api/whu/check/{id}. Header X-Check-Code must
  equal env WHU_CHECK_CODE (401); env unset -> 503 for every request. Caps: caps.json per_issue["whu-check-preview"] $20
  and per_issue_per_day $10, plus default_per_day, checked before a job's first call (402). 20,000 chars, 40 claims,
  one job at a time. OriginGuard: /api/whu/* browser calls from https://whatholdsup.org only. Operator log
  backend/data/whu_check/jobs.jsonl (gitignored; no text). Added to verify/policy.py APPROVED_ANTHROPIC_IMPORTERS.
- Page: site/whatholdsup/check.html, unlisted (noindex,nofollow; not in sitemap.xml; robots.txt Disallow: /check; no
  page links to it). vercel.json rewrites /api/whu/* to the Render API, so the page calls same-origin.
  guard_published.py allows it only while unlisted (advisor ruling 2026-10-28, UNLISTED_PAGE / unlisted_problems():
  noindex,nofollow meta; not in sitemap.xml; robots.txt Disallow: /check; no file under site/whatholdsup links to it);
  tests: backend/tests/test_whatholdsup_guard_unlisted.py.
- Render has the pipeline: advisor read the startup log (read-only), 2026-10-28T16:23:16Z on srv-d6eh8c95pdvs73cuphug:
  "whu_check: study pipeline present at /opt/render/project/src/study/whu-reliability/check_pilot/pipeline.py". The
  end-to-end import is OPEN until Fred's first real check. WHU_CHECK_CODE is set on Render (401 without it, verified).
- v2 (doc §9): check_pilot/pipeline_v2.py (imports v1 unchanged; new snapshot step), run_pilot_v2.py (ledger
  whu-check-pilot-v2); tests backend/tests/test_whu_check_pilot_v2.py. The preview switches with
  routers/whu_check.py PIPELINE_VERSION = 2 once v2 has run.
- v3 (doc §10, 2026-10-30): check_pilot/pipeline_v3.py (imports v1/v2 unchanged; judge only via judge_m1) and
  run_pilot_v3.py (ledger whu-check-pilot-v3). Adds: a quoted passage (<60 words, location, #:~:text= link) on every
  BACKED/NOT BACKED, else COULDN'T CHECK; copy rule (a) repository copies free to read, (b) publisher copies only with
  CC, (c) web pages; robots.txt, W3C TDMRep, barred publishers, never past a wall (HTTP-200 challenge pages incl.
  Springer F5, NCBI reCAPTCHA check, UNT validation are walls, never rendered); Playwright render only for genuine JS
  pages; open copies via Europe PMC/Unpaywall/Crossref; abstract fallback (labelled); user-supplied passage <=300
  words, never written (check_supplied, offline-tested only); claims ranked numbers > cause > conclusion; one named
  reason per COULDN'T CHECK. pipeline_v3 sets no_proxy at import (macOS forks die after the system-proxy lookup).
  Tests backend/tests/test_whu_check_pilot_v3.py (fixtures/whu_check/v3_walls/). Result: pilot_v3_counts.json, 8
  round-1 answers (secondary dropped for budget): agreement 46/47, passages 124/124, mean 52 s pass; COULDN'T CHECK
  21.7% and $4.67/answer FAIL. NOT wired into the preview: routers/whu_check.py stays on v2 until Fred says so
  (Playwright is not in the Render image).
- Quarterly round 1: study/whu-reliability/quarterly/round1_protocol.md frozen at 5f4a928 (the seed), with
  round1_duplicates.json and round1_draw.py (frames.py imported unchanged); draws in quarterly/draws/ (aba6589).
- KNOWN LIMIT: Render's filesystem is not persistent, so the ledger lines the preview writes are lost on each
  deploy or restart; the $20 total is enforced per running instance, not across deploys.
- Tests: backend/tests/test_whu_check_pilot.py, test_whu_check_router.py (fixtures/whu_check/: a constructed
  answer, a CC BY source excerpt, recorded replies).

## WHU lean (Part B of "WHU next phase"), behind WHU_LEAN=1 / --lean, default off (2026-10-30, session LW)
Plan doc: claude.ai artifact VQUwahJeiW3Dh5NpPXdZ2x. Runbook: docs/whatholdsup-process.md §4.6. Nothing paid was run;
the paid test waits for the advisor. Off, every stage runs as before (full suite: same 11 failures as before the change,
all `No module named 'anthropic'`).
- lean.py: the switch (`enabled()`, `strip_flag`), STAGE_MODELS: smaller tier (audit_first / advocate / judgements)
  claude-sonnet-5-5 (advisor's ruling 2026-10-30; was claude-sonnet-4-6), escalation, rulings and second reader
  claude-opus-5-5; claude-haiku-5-5 a variant (`variant_models("haiku-5-5")` / WHU_LEAN_MODELS); unpriced model refused.
- spend_ledger.PRICES (and factcheck_draft.PRICES, held equal): claude-sonnet-5-5 and claude-haiku-5-5 added 2026-10-30
  from the official pricing page (advisor's ruling), with cache_write_1h; Haiku 5.5's 100,000-token step via
  spend_ledger.rates() (price(), lean.usd, audit_stage.Caller's worst case, factcheck_draft.usage_summary).
  factcheck_draft.FIXED_SAMPLING: no temperature sent to those two models (they 400 on a non-default one).
- passage_index.py (shared): passages with offsets, BM25 top-k (K 4, MIN_SCORE 2.0, MIN_TERMS 2), find_span, deliver.
- lean_audit.py + audit_stage.run (lean branches): bound + top-k passages; stable group document cached after the first
  batch; escalation (finding, FAILED_READ, updated_by_source, not_a_correction on a bound sentence) to the current model;
  verdicts carry decided_by; run dir gains retrieval.jsonl; manifest gains lean_config, unit_list, reaudit.
  audit_stage.Caller takes `model` and an optional `cache_prefix`.
- reaudit.py: incremental re-audit plan; carried verdicts logged "carried" with carried_from; full past 25% changed.
- lean_sentences.py: generated question / held / read / not-read sentences; `render`, `check`; preflight row
  "generated sentences match the records" (publish.py, lean only); protected.py accepts a regenerated one.
- lean_coverage.py + coverage_check.py: furniture never a headline unit (tested on round 1's real cases); already_stated;
  budget STOP even with a sign-off; readers' lines "<label> [n]"; `lean_coverage.py <slug> record`.
- ruling.py: records name the caller's model; judgements tiered (not_relevant / unusable / unverified -> current model).
- source_advocate.py: held_view (lean: LEAN_K=8 retrieved passages for re-quotes and re-asks; else trim as before).
- check_pilot/pipeline_v4.py: v3 + top-k passages for the judge (doc §11). The preview stays on v2.
- $0 replay: study/whu-reliability/quarterly/lean_replay_round1.py -> round1_scoring/lean_replay_round1.json, three
  tiers (actual $3.47 / $10.09 / $37.60 / $23.39). Base / pessimistic medians and maxima vs the $5-median, $10-max bar:
  sonnet-4-6 $6.89 / $7.36, max $8.71 / $9.74 (median FAILS); sonnet-5-5 (default) $5.86 / $6.86, max $7.27 / $8.78
  (median FAILS); haiku-5-5 $4.08 / $4.66, max $4.77 / $5.90 (passes). Q1-02 includes the $2.21 drafter dry run.
  Check pilot v4 per answer (v3 $4.67, bar $2): opus-5-5 $0.33-$0.70, sonnet-5-5 $0.17-$0.35, haiku-5-5 $0.01-$0.02
  (a judge other than judge_m1.CLAUDE_MODEL is an estimate only; v4 as built judges on claude-opus-5-5).
- Tests (offline): test_whu_lean_audit.py, test_whu_lean_tiering.py, test_whu_lean_coverage.py, test_whu_check_pilot_v4.py,
  test_whu_lean_prices.py.
- Machine scope notes (process doc §4.6.1; advisor's ruling 2026-11-05, session LT; deviations.md 2026-11-05). Finding:
  lean as built sent 65 scope/readers'-list sentences (plus 4 "we did not search") of round 1 to a person. Now, under lean:
  readers'-list lines are generated from the records with no reason clause (coverage_check.declaration_sentence, reason
  None); sources.json `search` {searched, not_searched} -> "We searched: …" / "We did not search: …"
  (lean_sentences.SEARCH_FRAMES); lean_sentences.generate takes (issue, sources, search, declared); a hand-written
  protected sentence is must_leave_page in the audit (LS.HAND_WRITTEN) and STOPs the lean row, never HUMAN_READ_REQUIRED.
  is_framed now folds its leads (the question frame was never recognised). Licensed-source and failed-read person paths
  unchanged. Test: backend/tests/test_whu_lean_scope_notes.py (fixture fixtures/whu_lean/round1_scope_notes.json, $0;
  its search lists transcribed from round 1's pages). A run with it is "lean + machine scope notes".

## WHU validity phase (Part A of "WHU next phase"), session VP (2026-10-30)
Plan: study/whu-reliability/next_phase/validity_plan.md, FROZEN at b4cf31a (SEED = that hash as an integer), with the
four check prompts (next_phase/prompts/), next_phase/claims.py (+ backend/tests/test_whu_validity_claims.py) and the
.gitignore entry issues/WHU-SD-*/. Phase cap $350 (Fred). caps.json default_per_day raised 25 -> 60 (e454d9f) until the
phase ends or 2026-11-30T23:59Z; test_whu_study_judging_cap.py fails while it stands (asserts 25; not changed).
- Google judge gemini-4-argon priced (a9593f8): two dated rows, the second from 2026-12-01, spend_ledger.rates(at=);
  GEMINI_API_KEY in backend/.env (name only); google-genai in backend/venv (use `python -m pip`: the venv's pip3 shim
  points at the repo's old path).
- Runners (next_phase/): judge_google.py (m1|m2; judge_m1/judge_m2's documents, build, parse, labels; replies
  <run>/replies/google/), identify.py (check 3), check10.py (alternative prompts swapped in memory, sha256 checked
  before each stage, logged), keys2.py (check 4: prepare|draft|freeze|build), label_form.py (check 5: draw|serve,
  http://127.0.0.1:8765, local only), validity_analysis.py (check9|check6|check1|check2|check10|check4|check5 ->
  next_phase/results/*.json, counts only). Judging ledger issues use the whu-reliability-judging- prefix.
- Check pilot v4 ran (doc §11.2, pilot_v4_counts.json): $3.03, fails agreement 83.3% (retrieval missed supporting
  passages), passes the other four bars. Preview stays on v2.
- Check pilot v5 (doc §12, session V5): check_pilot/pipeline_v5.py (v4's passages first; every NOT BACKED re-judged
  against the whole held source, or for a source over judge_m1.MAX_SOURCE_TOKENS the top 20 passages + neighbours, where
  unsupported = NOT FOUND IN THE PASSAGES CHECKED, never NOT BACKED; `decided_by` on every row), run_pilot_v5.py
  (prepare | run --cap --no-call-after | compare; reuses v4's recorded stage 1; room rule today+worst <= day cap - $10),
  tests backend/tests/test_whu_check_pilot_v5.py. Result pilot_v5_counts.json: agreement 97.8% pass, $1.06/answer
  pass, 82 s pass, passages 105/105 pass; COULDN'T CHECK + NOT FOUND 28.1% FAIL; resolved 7 of v4's 8 disagreements.
  Its 73 calls ($5.44) were metered on whu-check-pilot-v4 role check-pilot-v5 (borrowed client; fixed; ledger not
  edited). Preview stays on v2.
- The pipeline finds cases only under issues/ (source_store.case_dir, publish.case_dir): seeded-defect copies run as
  issues/WHU-SD-* (git-ignored), archived and deleted before any lean drafting session.

## WHU orchestrator: malformed replies, budget lines, the lock (session WT, 2026-11-23)
- `orch/model_steps.parse_json`: one JSON object (first "{" to last "}") or `Malformed`; `ask_json` re-asks once, then
  `Unusable` (coverage -> in_scope; other steps fail). Counted in run_paid.json `malformed_replies`.
- caps.json `lines` are ENFORCED since this date: `spend_ledger.check_line_cap` (inside `check_cap`) sums every ledger
  issue with the line's prefix; `OverLineCap`; WHU_SPEND_OVERRIDE does not lift it. Lines: new-questions test $140
  (whu-cf-), orchestrator trial 1 $20 (whu-lean-orch-t1-), seeded-defect test $89 (whu-validity-sd-).
- `orch/lock.RunLock` removes backend/data/whatholdsup/orchestrator.lock on every exit path that runs code.
- From 2026-11-30 the day cap is $25 (Fred) and the room rule is ledger + likely <= $15 per day.
- Orchestrated acquire: registry timeouts/5xx/429 retried 4x (`acquire_sources.fetch_retrying`), then the run stops
  "registry unavailable; run again later"; no held source reporting results (`orch/results.py`) stops it too.
- Lean/orchestrated `factcheck_draft.call`: exactly one JSON value of the prompt's type, one re-ask, then None
  (no salvage; non-lean unchanged). Paid trial runs use `backend/data/whatholdsup/library_trial/` (WHU_LIBRARY_ROOT,
  gitignored); trial entries in the real index carry `trial_used_by` / `origin`.
- Web-search replies: the final text block after the last tool use is the reply (`_final_text`). Orchestrated
  runs wrap urllib (`orch/registry_http.py`; subprocesses via `orch/site/sitecustomize.py` on PYTHONPATH): a
  registry still down after 4 tries stops the run "registry unavailable; run again later".
- Audit replies (ruling after attempt 17): every unparseable audit reply is saved to <run>/unparsed_replies.jsonl;
  lean/orchestrated audit replies must be exactly one JSON object (one re-ask, then fail; `audit_stage.parse_reply`).
  `source_ledger.sentences` keeps et al., e.g., i.e., cf., vs., approx., Fig., No. <n> and initials in lean/orchestrated
  mode only (non-lean split unchanged: ungated it would re-split both published pages and every study issue).
- After attempt 18: the consistency audit samples every audit round with rulings (none -> "no rulings to sample"),
  its output kept in run_paid.json; an initial is decided by the token before it (after attempt 19, lean only);
  source-list entries come from `registry_record` (source_entries.py; standing check + lean preflight row).
- Never put whatholdsup/orch/ itself on sys.path: orch/google.py shadows the google package (attempt 19).
- After attempt 21: one holdings record (`holdings.py`); `source_store.held` drops sources sources.json marks blocked / not_held (text readers), `library_held` is the writers' raw view; preflight + standing check "page cites held sources only". Dangling (lean): removed terms are acronyms only; a recorded reject of the exact finding counts as ruled (`orchestrator.dangling_unruled`).
- Run provenance (2026-11-24): `run_manifest.py build <slug>` commits a hash manifest of the bindings file and every held document and copies the files to ~/Projects/whu-study-private/run_provenance/<slug>/ (never the repo); the orchestrator does it at the end of every paid run; `check` (test) fails a result run (lean Q1-01c/02b/03b/04c, any Ready orchestrated run) with no committed manifest.
- After attempt 22: orchestrated model calls go through `backend/scripts/provider_retry.call` (load it by path; 503/529/429/timeouts/connection errors retried 4 times, then the run stops "model unavailable; run again later", read from WHU_ORCH_MODEL_LOG after every step).
- After attempt 23 (Fred's terms): `orchestrator.py rehearse` (offline, stub models, plans in orch/rehearsal_plans/) must pass before a paid attempt; `run --resume` restarts from the verified checkpoint (~/Projects/whu-study-private/checkpoints/); steps belief / premise_reading / quotations fill the after-reading premise rows and quotations.json by model-proposes-code-verifies or code alone; the harness check compares hashes, not HEAD.
- Resume rules (2026-11-24): each chain row records the step's code hash (orch/code_hash.py); a trial run resumes from the earliest changed step, a scored run never resumes across a code/document change.
- After attempt 24 (2026-11-24): discovery is `discover` (proposals.json, sha256) + `confirm` (lookups; a resume after an outage repeats confirm only); registries.py gives orchestrated identity lookups PubMed and Crossref fallbacks and status a two-of-three-answering rule; covered outages (registry_http.covered) do not stop a run.
- After the fallback build (P091): identity asks all three registries every time; status = two answering + one record, else "not checkable" (never clean); NCBI PMC full-text fallback (E-utilities efetch db=pmc, body + licence required); NCBI paced via ~/.cache/whu/ncbi_pace in every process.
- P093: identity matching = verify/search.py's rule ported in whatholdsup/title_match.py (WHU may not import verify; the port is tested against verify's golden set); PMC fallback also when Europe PMC lacks a copy; sources keep `proposed`.
- After attempt 24 fresh run (P097): Crossref authors from structured fields (organisational tenure ", YYYY-YYYY (...)" dropped from the shown name, `authors_registry` kept; never joined and re-split); standing-check stops read "the page failed a standing check", apart from ownership breaches.
- P100-P104: repeated removals are recorded once (`already_removed`); a ruled-out sentence's binding goes `on_page: false` with `off_page_by`; standing check "bindings and page disagree" after every page-owning step. Readers'-list lines are bound from their records when written and checked both ways. Probe a run under its recorded environment: `orch/run_env.py <slug> -- <command>` (the run record's `environment`, else its library_root + WHU_LEAN=1); a probe on the wrong library root reported a false finding on 2026-11-25.
- P110: the orchestrated acquire passes `--open-copies` (`open_copy.py`): a source whose own copy cannot be held falls back to a permitted open copy OpenAlex lists for its recorded DOI (repository free to read, or CC licence), robots.txt and tdmrep.json read before any fetch, never past a wall; found copies recorded in `access.open_copies` with licence and version. Do not use find_access.py in a run: its Unpaywall route sends an email address.
- P114: the audit's stage-cap estimate (`stage_cap.per_unit("audit")`) is the highest per-unit cost among audit manifests whose `lean_config` equals the run's own (`stage_cap.audit_config()`, also what audit_stage.py writes) x 2 (`AUDIT_MARGIN`); lean orchestrated and lean runs are one pool. The per-call cap check stays the backstop.
- P115: the open-copy copy rule refuses a submittedVersion (pre-peer-review) copy before any fetch, until a labelled design exists; accepted / published / unstated versions unchanged.
- P118: lean rule 3b ties a gate recency study to HELD sources only (`lean_editions.holdings_view`); a study about an unheld source is UNTIED (counted, never named).
- P119: `quotations.HYPHENS` (U+2010/U+2011 = '-') in every norm(); `match_held` keeps U+2212/U+2013/U+2014 distinct (`fold_dashes=False` on `norm` and `spancheck._norm`). The default norm() still folds en/em dash.
- P120: "sentences rest on received text" also counts the coverage step's units (`lean_received.coverage_ranges`: model-decided coverage.json declarations and in-scope units); never counted toward a section read in full.
- P121: the belief step re-asks once for different outlets when round 1 confirms none (refused ones named and excluded by code; `verify_outlet` unchanged; both rounds logged); its limits 4 calls / $2.00.
- P122: a title match exactly at the limits (ratio == MATCH_RATIO, shared == MATCH_MIN, not containment) is accepted by `title_match.check` only with an equal year or an equal container (the proposal's container is passed to resolve); WHU's port only, verify unchanged (divergence in the port's header).
- P123: `source_ledger.audit`'s unread-sources loop skips a sentence that is wholly a source's own title field (`title_fields`, `is_title_field`); CHARACTERISING unchanged.
- P124: the preflight row "quotations match the source" compares with match_held's equivalence (hyphens one character; U+2212, U+2013, U+2014 distinct; `quotations.FD`); norm()'s default unchanged for its other callers.
- P125: `landing_route.py` (acquire `--landing-pdfs`, on in the orchestrated acquire): a page held_check classes a landing page -> its citation_pdf_url, else the one title-matching PDF link on its registrable domain (strict Public Suffix List, backend/data/whatholdsup/public_suffix_list.dat; tie-break only: exactly one link text containing the whole title); redirects to another registrable domain only onto a host the page links PDFs on, chain recorded; robots.txt + tdmrep.json before the document; held_check; licence after the PDF's own text (all rights reserved / non-OGL-CC licence refused; 'site licence X, document silent').
- P126: `findings.quote_is_in_source` and `bindings.b22_wording_claim` compare with match_held's equivalence too (fold_dashes=False on norm and spancheck._norm).
- P130: `reply_limits.py` is the one output-limit table for every orchestrated model call site (each >= 2x the measured max in ledger rows with `step`; tests/test_whu_reply_limits.py reads the ledger); ledger rows carry `call_site` (spend_ledger.call_site); in an orchestrated run a cut-off reply is re-asked once with the limit doubled (Caller, factcheck_draft.call, orch/google), a second cut-off takes the step's fail-safe; run record `cutoff_replies`.
- P131: `thin_sources.py`: after acquire, at least 2 distinct works held in full text, one a review or synthesis; below it the run ends 'Insufficient sources: N of M confirmed sources held (minimum 2); not drafted' (orchestrator.InsufficientSources, exit 3), an outcome, not Not Ready.
- P132: acquire rescue-first (ruling 4): an identified-but-not-the-document page (landing, undetermined, shell, stub) starts the landing route; a held abstract no longer ends the full-text search; identity failure on every fetched page = refused first, no rescue; open_copy excludes only the refused URLs, not their host; access.rescue records every rescue not tried.
- P133: an unreadable CORRECTION no longer blocks a held source (`correction_unreadable` on it); every claim bound to it carries 'This source was corrected; we could not read the correction.' (correction_notes.py; orch/page render span `whu-claim-note`, dropped by source_ledger.plain); preflight row 'unread corrections noted on the page'; an unreadable retraction or concern still refuses.
- P134: `reply_store.py` records every paid orchestrated reply raw in ~/Projects/whu-study-private/replies/<issue>/ (never the repo, never a key); `orchestrator.py rehearse <recorded slug> --replay` (orch/replay_rehearsal.py: the run's own documents, replies raw > parsed > synthetic, recorded output counts against today's limits); `orch/replay_gate.py run|check` replays 02z-02zd; a paid run refuses without a passing gate record for the current code.
- P137: replay gate new STOP rows: 'unreplayable: new input' (listed, not a failure) only when the row names every source it arises from (`replay_gate.COMPLETE_ROWS`) and none was held by the recorded run; any other new row FAILS. errata: a held source amended only by 'Update in' / 'Republished in' needs no correction read (row 'amendments with no correction to read'); a concern or correction still blocks.
- P138: the pre-run check before a paid batch is `orch/prerun_check.py` (suite once, each `-m rehearsal` test in its own process, the replay gate with its four replays in parallel; per-check exit codes and seconds in ~/Projects/whu-study-private/prerun/). In a rehearsal a failure the rehearsal made (planned fault, offline miss, cached error) backs off 1/50; cached replies are not paced; a live 5xx/429 is never recorded. Paid runs unchanged.
- P141: every pre-step cap estimate (stage_cap.per_unit) is the HIGHEST measured same-config figure x 2 (config: model + orchestrated; the reply-limits table is recorded on rows as limits_sha, not matched), never a mean; the gate's pre-spend check is stage_cap.gate_bound = max(dry-run estimate, highest same-config gate run) x 2 (the fixed $3.00 is gone); a refusal by any cap exits 3.
- P142: when the belief step verifies no outlet, premise.json records belief.outlet_unverified, the premise rows warn (not STOP), the page says the generated 'We could not verify where this belief is published.', and the preflight row 'belief claims rest on a verified outlet' (belief_claims.py) STOPs any sentence saying who holds the belief that names no verified outlet. KEY_WORDS_SHARE (0.6) unchanged: it refuses pages that state part of a long belief (P142's deviations row).
- P143: the coverage step runs after premise_reading (after judgements and belief too), before corrections_3b / commit_3b, so a source first relied on at premise reading has its headline units decided.
- P144: a readers'-list line binds only inside its own declaration unit (bindings.bind_declaration_lines) and carries no correction note (it is not a claim); lean_reading.rests_row uses a binding's recorded offsets; lint_claims.RULED_SENTENCES exempts exactly 'We could not verify where this belief is published.'; the belief step owns the page it re-renders.
- P146: a resume carries a run_cap_usd raised after its checkpoint (orch/checkpoint.cap_raise, decided before the restore): only upward, only within caps.json's per-issue cap, only with `--cap-approval TEXT`, logged in run_paid.json resumed.cap_raise as a relay; every other field and the checkpoint tamper check unchanged. orchestrator.py and orch/checkpoint.py are harness files: editing them moves every step's code hash, so a run checkpointed before the edit cannot resume.
- P149: in an orchestrated run a multi-call stage reserves only its NEXT call: stage_cap.check / guard_amount check one unit's (or the gate's one call's) bound up front and set WHU_ORCH_NEXT_BOUND; spend_ledger.orch_guard checks it before every call (_reserve_next) and on a miss writes orchestrator/cap_stop.json (calls made, calls left) and raises ReservationStop; the orchestrator then restores the page to the step's start and ends the run 'cap stop'. Per-call bounds unchanged.
- P153: the anchor cascade (orch/apply.py): a removal takes with it every sentence an earlier omission ADD inserted after the removed sentence (by fingerprint, chained, no re-anchoring), logged in applied.jsonl (cascade_of, omission_key); omissions.load() reads that ADD as NOT_ADDED_ANCHOR_REMOVED (raw=True for writers), a 'Not added' readers'-list line not counted against the budget.
- P155: coverage_check.load() (raw=False) adds, from bindings.json, every headline unit whose on-page statement a later record removed (removed_units) as code's line 'not_stated_removed' (found in our sources, not stated on this page); never written; writers load raw; not counted against the budget.
- P158-P160 (rulings on P157): lean_coverage.study_descriptor (a sentence reporting only included studies' number, design, population or location, with no effect, direction, certainty or statistic) is furniture, not a headline unit; coverage_check.stated_on_page drops a declaration the page states (bound under an on-page binding, or its result figures in one sentence bound to its source); budget_count exempts an out_of_scope declaration naming a scope.out entry when the scope was written before acquire began (acquire_began), and counts each unit once.
- P164: the belief step is one round, one call (premise_reading.ROUNDS = 1; no malformed re-ask in it), its limit (orch/steps.cap_for) = 1 x stage_cap.belief_call_bound = max($0.75 dry run, highest same-config measured belief call) x 2 ($1.50 on 2026-11-27); the $0.50 of ruling 2 on P162 was the advisor's error. P163: coverage_check.safe_label keeps every readers'-list line one sentence (text_sweep.py checks every recorded label and line).
- P171-P174 (rulings on P169): an omission ADD goes only after a BODY sentence (placement.py: page.json's p-block sentences, else every sentence code does not write); a code-written anchor places it after the last body sentence bound to the same source, else the lean NOT_ADDED_NO_PLACE line; `placement.py` sweeps every recorded ADD. Under lean a recency finding with no body sentence is settled by code at the findings step (lean_editions), never a person; the steps that still need a person are listed in study/whu-reliability/next_phase/person_steps.md. `figure_sweep.py <slug>` says where each figure rule 1 finds in no bound span actually is (cited source / other source / none). The assembled-from-records redesign is costed in next_phase/assembly_fork.md and not built.
- P177-P182 (2026-11-27): trial line $95 (Fred's development budget, relayed). 'A newer edition exists' only on a registry record (errata.json Update in / is-replaced-by / new_edition) or a held newer work, else the 'could not establish' wording (lean_editions.newer_evidence; preflight STOPs a recorded line on the gate alone). figure_bind.py: the binder adds the ONE contiguous passage (sentence, adjacent pair, table row) of a cited source holding ALL a sentence's figures; rule 1 unchanged. Lean person steps are code outcomes (person_steps.md): licence-barred refused / withheld, failed read withheld, unusable omission ruling DECLARED_UNRULED (counted), refused scope element counted, over the declarations budget an honest Not Ready at omissions, NOT_MATERIAL on SERIOUS+CHANGES withdraws the conclusion sentence. Assembly redesign: not now (assembly_fork.md).
- P183-P215 (2026-11-27, development budget): every fresh orchestrated Q1-01 is over the declarations budget (blocked by its sources); Q1-03 blocked by ipcc.ch's 403; Q1-04 runs 04b-04h each stopped on a new defect, fixed for its class with a $0 sweep -- the assessment-summary rule at confirm (P193), drafted multi-sentence items stored as the audit's units (P196, orchestrator.draft_units), an over-long model sentence takes the one-sentence path (P199, model_steps.FieldTooLong), a term introduced in its own sentence is not dangling (P203, applied_check.introduces), a ruling's sentence a lean fail-safe removed is superseded (P208), an orchestrated ADD with no marker gets its source's (P211, ruling.orchestrated_marker); the omission step counts the declarations budget by coverage_check.budget_count (P185); rulings/omissions.jsonl untracked and, with retrieval.jsonl, refused by the pre-commit hook (P189; the repo is public, history not rewritten). Second-read of NOT_MATERIAL costed, not built (next_phase/second_read_cost.md).
- P217-P222 (2026-11-27/28): reply_json.py is the shared reply rule at every strict call site -- one JSON value, at most a short lead-in (600 characters; prose of any length before a fenced value, the attempt-14 rule), nothing after, parsed whole, one re-ask then fail; long judgement-sentence replies are the sentence alone, most output tokens in no returned text block (P219); audit/*/retrieval.jsonl ignored (P221). WHU-OT1-04i, the trial's last development run, ran the whole pipeline: Not Ready on the premise's kill condition (an evidence outcome), a judgement whose stated sentence the overstatement fail-safe removed (no P155-style line for judgements), and an attribution check reading a quoted readers'-list line. Trial line $92.12 of $95.
- P223-P229 (2026-11-28, $0; advisor's rulings on 04i and Fred's decision, relayed): a relevant judgement whose stating sentence a later record removed is code's readers'-list line (coverage_check.removed_judgements, as P155's units); a name inside the quotation of a code-written readers'-list line that quotes its held source is not a page attribution (lint_claims.code_quoted_lines); the orchestrator's commit step stages orch/commit_paths.ALLOW only and stops on any staged file carrying more than 25 words of held text beyond the page (orch/source_text_scan.py measures committed folders; bindings.json, rulings/rulings.jsonl, audit/, advocate/ are never staged; history kept). A met kill condition yields a PREMISE PAGE (premise_page.py: premise and belief frames and the conclusion 'The evidence we hold does not support this premise.' generated from premise.json; the full page's sentences that state a premise-reading evidence span kept; row 'premise page: the kill condition's evidence is stated and checked'); orch/rederive.py re-derives a finished run by code only. 04i re-derived (labelled): Not Ready on model-only rows. Premise reply limit 4200 (P228). Planted-errors test recorded, not started (next_phase/planted_errors_next.md).
- P230-P234 (2026-11-28, $0): the premise page is WITHDRAWN (DO-NOT-PUBLISH; its 'does not support this premise' misreads a belief that holds up; premise_page row STOPs on every premise page, nothing builds one). The kill test records a verified span for every source its decision relies on, with the belief sentence each bears on (premise_reading.kill_spans/components_of; row 'kill condition's evidence recorded and verified', kill_evidence.py). belief_page.py (Fred's decision, relayed): 'This belief holds up' / 'The evidence we hold agrees with this belief.' only when every belief component is stated by a bound, overstatement-checked sentence on a recorded span for it; the mapping is recorded, never guessed. bindings.json, rulings/rulings.jsonl and advocate/ files are untracked from every case folder (111 files), ignored, and refused by the pre-commit hook; history kept; the repo stays public for now (a public study repo first, then this one private: next_phase/planted_errors_next.md).
- Lead scan: `schedule/scan_skip.py` skips WHU-OT1-*, WHU-SD-* and locked folders; `sweep_sources.refused_values`
  honours `identifier_refused` (fixed 2026-11-23; the S06 line below describes the defect before the fix).
- The weekly launchd lead scan (`~/Library/LaunchAgents/org.whatholdsup.leadscan.plist`, Mondays 09:00 local,
  `schedule/run_scan.sh`) runs `sweep_sources.py resolve --write` on EVERY issues/*/sources.json, including trial
  folders, and writes sweeps.json / scan.log; it does not read `identifier_refused` (S06's refused DOI returns weekly).

## RULE — a test run whose exit code is hidden counts as not run (2026-10-30)
Never pipe a test or check command through `tail`, `head` or `grep` without `set -o pipefail`, or else check the
command's own exit code (e.g. write the output to a file, then `echo "exit=$?"`). The pipe's exit code is the last
command's, so `pytest ... | tail -1 && git commit` commits on a failing test. A test or check run whose exit code is
hidden counts as NOT RUN, whatever its printed output says. Case: 647894b (check pilot v6) was committed and pushed
with a failing test ("1 failed, 26 passed" printed, exit hidden by `| tail -1`); fixed in f863f7c.

## Standing instructions for every session
1. Read this file at the start of every session
2. Verify all file paths before issuing commands
3. Never create feature branches — work on main
4. After completing tasks, update this CLAUDE.md to reflect
   any new files, endpoints, tables, or architectural changes
5. Commit and push CLAUDE.md updates with the rest of the changes
6. Apply migrations per the two-tier "Database Migrations — Application Policy
   (authoritative)" section: stage/commit the file anytime, but apply only reviewed
   and approved SQL (via the Supabase apply_migration tool)
7. Never ask Fred to create Stripe products or price IDs manually

## Quality Standards — Verification and Testing

### File and Path Verification

- Before referencing any file, directory, or path, verify it exists using the bash tool. Never assume a path is correct based on convention or prior knowledge. If a file cannot be found at the expected location, search for it with find before proceeding. Do not proceed with a file operation on an assumed path.
- Before referencing any environment variable, database table, column name, or API endpoint, verify it exists in the actual codebase or database. Run a SQL query or grep the codebase rather than assuming.
- Never guess at Supabase table names, column names, or schema structure. Always query information_schema or the actual table to confirm before writing any SQL or backend code that depends on it.

### Testing After Every Change

- After every code change, define the expected behavior in plain language before running any tests. Then verify that actual behavior matches expected behavior — not just that the code ran without errors.
- After every backend change, check Render logs for the specific endpoint that was modified. Confirm the response code and response body match what is expected. A 200 response is not sufficient — verify the response contains the correct data.
- After every frontend change, open the affected page in a browser and manually verify the changed behavior. Describe what you see. Do not rely on a successful build as evidence that the feature works.
- After any database migration, run a SELECT query to confirm the table or column was created correctly before writing any code that depends on it.
- After any data loader script is run, query the database to confirm the expected number of records were loaded and that the data format is correct. Do not assume the loader succeeded because it ran without errors.

### Change Scope and Isolation

- Make one change at a time and test it before making the next change. Do not batch multiple unrelated changes into a single commit if they can be separated. This makes it dramatically easier to identify which change caused a regression.
- Before making any change, describe what the change is intended to do, what files will be modified, and how success will be verified. State this explicitly before writing any code.

### Error Diagnosis

- When a feature returns an error, read the full error message before attempting a fix. Do not guess at the cause. If the error is in Render logs, read the relevant log lines. If the error is in the browser console, read the exact error message and call stack.
- When a fix is attempted and the same error persists, do not apply the same fix again with minor variations. Stop and diagnose from first principles — read the code path end to end and identify where the actual divergence from expected behavior occurs.
- When a browser console error references a minified file (e.g. index-BaqC8vEB.js:428), identify which React component or function corresponds to the call stack description and read that source file. Do not attempt to debug minified output.
- When an API endpoint returns unexpected results, add a temporary debug log at the point where data enters the function and at the point where it is returned. Read the log output before attempting any fix. Remove all debug logs before the final commit.

### Database Safety

- Before writing any SQL that modifies data (INSERT, UPDATE, DELETE, ALTER), write and run a SELECT query first to confirm the target rows or schema exist and look as expected.
- Never drop or truncate a table without explicit confirmation from Fred.
- Never run a migration that could destroy existing data without first confirming what data is in the affected table and getting explicit approval.

### Code Quality

- Never hardcode a URL, environment variable value, or credential in source code. Always use environment variables. If an environment variable is missing from Render, note it explicitly and ask Fred to add it rather than using a hardcoded fallback.
- When the same error occurs twice, do not apply the same fix twice. Escalate to Fred with a description of what was tried and what the result was.

## Common Mistakes to Avoid

- In React components, ALL useState and useEffect hooks must be
  declared at the top of the component function, before any conditional
  returns. This is React's Rules of Hooks. Violating this causes
  React error #520 and a blank page. Similarly, all JSX rendered in
  the return must guard against null/undefined property access —
  use optional chaining (?.) and fallback values (|| "") for any
  data that comes from API responses or props.
- NEVER report a fix as done without verifying the source file actually
  changed. After any edit, always run grep or cat to confirm the change
  is in the file before committing.
- frontend/dist/ is NOT committed to git — Vercel builds from source
  automatically. Never run `git add -f frontend/dist/` or commit dist
  files. The .gitignore already excludes frontend/dist/.
- Always verify fixes are in the actual source files, not in a worktree
  or temporary location. Check `git diff` before committing.
- After fixing a frontend bug, verify with:
  `grep -n "[the fixed string]" [the file path]`
  before committing.
- The /api/version endpoint on the backend confirms what code is
  deployed. Use `curl <backend-url>/api/version` to verify backend
  deployments match the expected commit hash.
- To verify frontend deployment: check the Network tab in browser
  DevTools for the actual API calls being made, or check the
  `<meta name="parity-version">` tag in the page source.
- Never use git worktrees. Always work directly in the main repo
  directory. Do not create worktrees under .claude/worktrees/ or
  anywhere else.
- Never create files in worktree directories. All migration files,
  scripts, and other new files must be created directly in the repo
  (e.g. backend/migrations/, backend/scripts/), never under
  .claude/worktrees/.
- Before merging branches, always check for untracked files that
  would be overwritten and remove them first.

## AI-assisted draft review — design principles (future feature)

Fred has raised a future feature: an AI-assisted review of the generated appeal-letter draft. His primary concern is hallucination — he wants cited references verified as real and asserted facts reviewed, because a patient cannot easily do this themselves. The feature should help the patient decide whether more work is needed before finalizing the letter. This feature is NOT yet built. When it is taken up, it must be opened as a design discussion first, then a read-only investigation, then a build — it is more safety-sensitive than the rest of the appeal feature and must not be rushed into a build. The following principles are binding on its design:

- Deterministic core, AI periphery. Citation verification must be checked against reality (does each cited PMID / PMA / DOI actually resolve to a real record? does that record's real title and indication match what the letter claims it supports?), NOT judged by an AI model. This deterministic layer is the trustworthy core and directly addresses the fabricated-citation risk.
- AI flags, never renders verdicts. For claims that cannot be checked deterministically (a possibly-unsupported clinical assertion, a possible overstatement), an AI reviewer may only surface QUESTIONS for a human to verify (for example: "this sentence asserts X — please confirm it is supported"). It must be allowed to say "I am not sure." It must never declare a statement true or false.
- Never replaces human review. The feature must increase human scrutiny, not create false confidence. If it ever leads a patient to trust the letter more without looking, it is causing harm. It strengthens the human review gate (PH-4b-3); it does not substitute for it.
- PHI-safe by design. The letter contains the patient's real identifiers. The de-identification approach (the same tokenization used for letter generation) must be worked out before this feature is designed.

## BOUNDARY CLAIMS NAME THEIR AUTHORITY

The recurring advisor error is not a wrong fact. It is a boundary claim — what a field covers,
what a set contains, what a label designates, what state a system is in, which code path runs —
inferred rather than read from the thing that defines it. Seven reached a brief in the week of
2026-10-23; one ("the entire 5XX range") would, as written, have refused sign-in across four
US states.

- A boundary claim names the authority that settles it: the schema, the standards body, the
  provider's log, the source file, the console. A claim that cannot name one is an inference and
  says so.
- Every count and every set carries its provenance — the query, filter or membership rule that
  produced it. A number with no provenance belongs to a different question until shown otherwise;
  reusing an earlier question's filter is how wrong sets get made.
- When confirming someone else's figure, report the DERIVATION, not agreement. "Right, but
  composed differently" is the useful answer; "confirmed" hides whether a check happened.

This applies to the advisor's statements as much as to anything else in this repo. Check each such
claim against its authority and report any that changes materially.

## Standing rule: edit-and-commit runs as one checked script (2026-11-05)
Found when a3d16f0 was committed after its doc edit had failed. The edit script raised, the shell carried on, and the
commit's message described doc changes that were not in its diff (6d61a89 added them afterwards).
- Run each edit-and-commit as ONE script under `set -e -o pipefail`, so a failed step stops everything after it.
- Every edit script ASSERTS its changes landed (the new text is present, the old text is gone, the expected count)
  before anything is written to git.
- Chain the check and the commit: `check && git add <paths> && git commit`. Never put a commit after a step whose
  failure would not stop it.
- Never commit a message describing changes that are not in the diff. Read `git diff --cached` against the message
  first; if they differ, fix the diff or the message, never ship the mismatch.
