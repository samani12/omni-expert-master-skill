# Marketplace AI Commerce integration

Status: design specification for the existing OMNI EXPERT v0.4.0 business-integrations branch.
Scope: buying and selling new and used goods, with automation-first operation and explicit safety gates.

## 1. Product goal

Add a Marketplace Commerce workspace to the existing mobile dashboard. A seller enters a product once (photos, purchase cost, condition, and a few facts); OMNI prepares a validated product record, listing copy, pricing recommendation, image checklist, inventory entry, and channel-ready drafts. It then handles supported customer conversations and sales follow-up, while respecting the capabilities and permissions actually granted by Meta.

This module is not a promise of unrestricted automation of a personal Facebook Marketplace account.

## 2. Platform constraints (must shape the implementation)

- Meta documents a Marketplace Partner Item API for eligible Marketplace partners. It supports creating, updating, and deleting partner catalog items through a product catalog. Partner access and supported countries are prerequisites; this is not a general API for every personal Marketplace seller.
- The partner program distributes partner inventory and sends buyers to the partner's website to complete transactions. It is not the API for reading arbitrary public listings or managing a personal seller inbox.
- Do not scrape Marketplace pages, automate personal-account browser sessions, store Facebook passwords, bypass CAPTCHA, or imitate user activity.
- For ordinary sellers without partner API eligibility, OMNI can generate the listing and keep it ready for the user to publish manually. Do not label a draft as published.
- Facebook Page Messenger can be integrated through the official Messenger Platform when the Page, app review, permissions, webhooks, and messaging window/policy requirements are satisfied. Marketplace personal inbox access must not be assumed.
- WhatsApp Cloud API remains a separate supported conversation channel, subject to opt-in, template, webhook-signature, and messaging-policy rules.

References:
- Meta Marketplace Partnerships: https://developers.facebook.com/docs/marketplace/partnerships
- Marketplace Partner Item API: https://developers.facebook.com/docs/marketplace/partnerships/itemAPI
- Meta Webhooks: https://developers.facebook.com/docs/graph-api/webhooks
- Messenger Platform collection: https://www.postman.com/meta/messenger-platform-api/documentation/iyp204x/messenger-platform-api
- WhatsApp Cloud API: https://developers.facebook.com/docs/whatsapp/cloud-api/overview

## 3. Architecture

Keep the existing FastAPI app, integrations router, hybrid provider selector, SQLite persistence, MCP endpoint, and mobile dashboard. Add a bounded commerce domain rather than mixing commerce logic into the generic chat endpoint.

Suggested package:
```
src/omni_expert/commerce/
  __init__.py
  models.py             # Pydantic input/output models and enums
  repository.py         # SQLite persistence and migrations
  products.py           # product lifecycle and validation
  pricing.py            # explainable pricing recommendation
  listing_writer.py     # localized listing content generation
  inventory.py          # stock, reservations, sold/withdrawn state
  workflows.py          # idempotent job orchestration
  channels/
    base.py
    marketplace_partner.py
    facebook_page.py
    whatsapp.py
```

The commerce service calls the existing OmniEngine for language and reasoning tasks. Provider selection stays in the current hybrid layer. All platform writes go through channel adapters with strict schemas, idempotency keys, rate limits, timeouts, audit records, and permission checks.

## 4. Product lifecycle

1. INTAKE: user uploads photos and enters a product name or lets vision-capable AI suggest one.
2. ENRICH: extract brand/model/category, condition, defects, included accessories, and missing facts. Never invent model numbers, warranty, authenticity, or condition.
3. REVIEW: ask only for critical missing facts; user confirms the generated product facts.
4. PRICE: calculate minimum acceptable price from acquisition cost, repair/cleaning, transport, fees, target margin, and comparable evidence when available. Show the evidence and confidence; do not claim live Marketplace price access.
5. CONTENT: generate title, description, category suggestions, condition disclosure, keywords, and localized variants (Darija/French/Arabic).
6. MEDIA: prepare crop/ordering guidance and image captions; preserve truthful product condition and avoid fake badges or watermarks.
7. PUBLISH QUEUE: choose a supported channel. If Marketplace Partner API access is verified, submit via partner adapter. Otherwise create a READY_FOR_MANUAL_PUBLISH draft and show the exact copy and photos to use.
8. SELL: process supported inbound Page Messenger/WhatsApp conversations, qualify buyer intent, answer from verified product facts, and create a lead/order record.
9. FULFIL: reserve stock, record payment/delivery status manually or through an explicitly connected provider, then mark SOLD and close/withdraw channel listings where authorized.

## 5. Data model (SQLite first)

### products
- id (UUID primary key), sku (unique nullable), title, brand, model, category
- condition (NEW, LIKE_NEW, GOOD, FAIR, FOR_PARTS), description_facts_json
- purchase_cost_minor, currency (MAD), target_price_minor, minimum_price_minor
- quantity_available, quantity_reserved, status (DRAFT, NEEDS_REVIEW, READY, PUBLISH_QUEUED, ACTIVE, RESERVED, SOLD, ARCHIVED)
- location_text, created_at, updated_at, created_by

### product_media
- id, product_id, storage_key, mime_type, sort_order, alt_text, created_at

### listings
- id, product_id, channel, external_listing_id, listing_url, payload_json
- status (DRAFT, READY_FOR_MANUAL_PUBLISH, SUBMITTED, ACTIVE, REJECTED, PAUSED, SOLD, ERROR)
- last_error, idempotency_key, submitted_at, updated_at

### leads and orders
- leads: id, channel, external_contact_id, display_name, phone_if_shared, product_id, intent, conversation_ref, consent_state, status, created_at, updated_at
- orders: id, product_id, lead_id, quantity, agreed_price_minor, currency, status (PENDING, CONFIRMED, PAID, FULFILLED, CANCELLED), delivery_notes, created_at, updated_at

### audit_events
- id, actor, action, resource_type, resource_id, result, reason, correlation_id, created_at
- Never log access tokens, secrets, full payment-card data, or unnecessary personal data.

## 6. API surface

All endpoints require the existing OMNI bearer authentication. Add request validation, pagination, ownership checks, and structured error responses.

- POST /v1/commerce/products — create product intake
- GET /v1/commerce/products — list/search/filter inventory
- GET /v1/commerce/products/{product_id} — product detail
- PATCH /v1/commerce/products/{product_id} — update confirmed facts
- POST /v1/commerce/products/{product_id}/analyze — AI enrichment and missing-facts report
- POST /v1/commerce/products/{product_id}/price — pricing recommendation
- POST /v1/commerce/products/{product_id}/listing-draft — localized listing package
- POST /v1/commerce/products/{product_id}/publish — enqueue only to a verified supported adapter
- POST /v1/commerce/products/{product_id}/mark-sold — update inventory and listing state
- GET /v1/commerce/jobs/{job_id} — inspect job status
- GET /v1/commerce/metrics — stock, leads, conversion, revenue, estimated margin

Webhook routes must verify Meta signatures before accepting events and deduplicate provider event IDs.

## 7. Autonomy policy

AUTOMATIC (once configured):
- classify uploaded product photos and prepare a draft;
- generate titles/descriptions/translations;
- calculate margin and warn below the configured minimum;
- save drafts, update internal inventory, deduplicate incoming events;
- answer supported channel messages using confirmed product facts;
- create a lead and notify the owner when the buyer asks for a discount, delivery exception, refund, or anything outside policy.

REQUIRES OWNER CONFIRMATION:
- confirm extracted product facts and condition before first publication;
- publish/update/delete external listings unless the account has an explicitly approved unattended publishing policy;
- accept an offer below target price or below minimum margin;
- confirm a sale, payment receipt, refund, shipment, or delivery completion unless a trusted payment/delivery integration verifies it;
- send outbound promotional messages or messages outside the channel's permitted messaging window.

NEVER:
- use account passwords or session cookies;
- scrape or automate the personal Marketplace UI;
- claim a listing is live without provider confirmation;
- invent product condition, authenticity, warranty, stock, price evidence, or buyer identity;
- store sensitive payment credentials.

## 8. Pricing engine

Use an explainable formula:
minimum_price = acquisition_cost + refurbishment_cost + transport_cost + platform_fees + desired_minimum_profit.

Suggested price may use verified comparable prices supplied by the user or an approved data provider, weighted by recency, location, condition, model match, and completeness. If no trustworthy comparables exist, label the result as cost-plus guidance, not a market valuation. Show:
- total cost basis;
- suggested asking price and minimum;
- expected gross profit and margin;
- comparable-source count, date range, and confidence;
- assumptions that the owner can edit.

Store all money as integer minor units with currency codes; never use floating point for persisted amounts.

## 9. Dashboard UX

Add a "Commerce AI" navigation item with:
- Overview: active drafts, live listings, unread leads, reserved stock, sold items, estimated gross profit.
- Add product: photo upload, cost, condition, location, quantity.
- Product workspace: AI facts, missing information, pricing, margin, listing copy, media order.
- Publishing queue: channel eligibility, draft/ready/manual-publish/submitted/active status.
- Inbox: supported Page Messenger and WhatsApp conversations, AI suggested reply, handoff control.
- Inventory and Orders: filters, reservation, sold/returned/archived status.
- Automation settings: allowed channels, reply mode, quiet hours, minimum margin, approval thresholds.

Every channel card must distinguish "Connected", "Credentials configured", "Permission verified", and "Publishing eligible". Configuration alone is not proof of API access.

## 10. Delivery phases and acceptance criteria

Phase A — foundation:
- SQLite schema/migrations, CRUD, product intake, validation, audit log.
- Tests for money precision, stock invariants, idempotency, and permissions.

Phase B — AI preparation:
- product fact extraction, missing-facts questions, multilingual listing drafts, explainable cost-plus pricing.
- Tests proving the model cannot silently invent condition/specifications or claim a market price without evidence.

Phase C — supported messaging:
- connect existing WhatsApp webhook; add Page Messenger webhook adapter only after Meta app permissions are confirmed.
- Verify signatures, deduplicate events, apply messaging policy, create leads, and support human handoff.
- Auto-reply disabled until consent and policy settings are verified.

Phase D — publishing:
- build Marketplace Partner adapter behind an eligibility/configuration feature flag.
- Do not activate until Meta confirms partner access, catalog ID, country availability, and required fields.
- Otherwise retain manual publish package and optional Facebook Page post adapter if Page permissions allow it.

Phase E — operational hardening:
- dashboard, rate limiting, retries with backoff, dead-letter queue, metrics, retention policy, backups, and security review.

Acceptance:
- A product can be entered once and produces a complete reviewable listing package.
- Re-running a job does not duplicate products, messages, or listings.
- Inventory cannot go negative and a reserved/sold product cannot be oversold.
- Every external action is attributable in the audit log.
- No feature claims Marketplace auto-publishing until a successful provider response confirms it.
- All new tests pass and the existing test suite remains green.
