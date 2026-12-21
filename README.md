# AIMAX — Updated UI Foundation

This archive preserves the modular Flask foundation and adds a redesigned responsive workspace UI with dedicated tool and admin-area views.

## Local setup
1. Install Python 3.11+.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env`; set a strong random `SECRET_KEY`.
4. Configure your database and run the project's database setup/migrations.
5. Start with `flask --app app.py run`.

## Important status
This is an updated foundation/UI build, **not a completed production AI platform**. Tool pages and admin sections are navigable interface scaffolds. AI providers, Zarinpal checkout, OAuth/SMS, persistent object storage, automated external-store publishing, APK builds, and full Persian translations are not connected/complete unless separately configured and implemented. The UI never claims a generation or payment succeeded when the backend is not configured.

Never upload `.env`, passwords, or API keys to GitHub. Render local filesystem storage is not persistent; use private object storage for production user files.


## Advanced tool workspaces
Each tool workspace now includes configurable style selection (multiple styles can be combined), a custom style field, quality selection, a dimensionality selector where applicable, a project description, and a dedicated specialist-assistant panel. The UI sends structured creation requests to `/api/tools/<code>/run` and assistant messages to `/api/tools/<code>/assistant`.

**Provider status:** These are implemented interfaces and API contracts, not a claim that AI generation is live. Both endpoints report a clear provider-not-configured response until a real compatible AI provider is integrated and configured. No fake output is generated. Existing account, market, billing, admin, and project files were left unchanged.

## AIMAX Market and wallet UI update

The mobile-first AIMAX Market workspace now includes product search, category filters, product preview cards, a seller submission form, sales-channel selection, and a wallet page entry point. The wallet data model includes an immutable `WalletEntry` ledger table; positive entries are credits and negative entries are debits. The UI intentionally does not display fabricated balances or claim that payments, payouts, or file delivery are live.

The Market product cards are illustrative preview content only. Live listings require authenticated marketplace APIs and approved products. Zibal subscription checkout and server-side verification are implemented in this update but require a real merchant credential. Marketplace commission settlement, secure file delivery, actual bank payouts, Cafe Bazaar/Myket publishing, and seller order confirmation still require their own integrations and permissions. Run database migrations after deploying this update (`flask db migrate` then `flask db upgrade`), or initialize a new development database with the project's documented setup.

Language switching now persists the selected language and applies the included English/Persian interface dictionary to the current workspace, with RTL/LTR direction changes. This is a first localization layer; complete translation coverage for every dynamically generated message, provider response, admin setting and future feature still needs a dedicated translation catalog and QA pass.

## AIMAX Market: configurable commission and buyer protection

Marketplace data models now include commission rules, orders, reviews and disputes. Commission resolution is:

1. Product-specific override (`scope=product`, `scope_key=<product id>`)
2. Category rule (`scope=category`, `scope_key=<lowercase category>`)
3. Global rule (`scope=global`, `scope_key=global`)
4. Default 15% when no rule exists

The owner can configure a rule with `PUT /api/market/commission` using JSON such as `{"scope":"category","scope_key":"game","percent":12.5}`. Use `{"scope":"global","scope_key":"global","percent":10}` for the default global rate. Percentages are validated from 0 to 100. Only the owner role can change rules. `GET /api/market/commission` lists rules for the owner.

Products support `stock_mode` values `single`, `limited`, and `unlimited`; limited products use `stock_quantity`. Approved product search supports `q` and `category` query parameters. Authenticated sellers can inspect their own submissions at `/api/market/my-products`.

Review submission requires a verified, delivered order and allows one review per order. Disputes are associated with an order and can be opened by its buyer or seller. The settlement helpers in `aimax/market/settlement.py` record the manager commission and seller proceeds in the immutable wallet ledger after server-side payment verification, and release seller proceeds only after confirmed delivery. They also remove single-copy listings or decrement limited stock after delivery.

**Important production boundary:** these helpers are not a payment gateway, payout rail, file-delivery service, or external-store publisher. Do not call `record_verified_sale` until a real provider callback has been verified server-to-server. Do not call `confirm_delivery_and_release` until a secure download/delivery workflow confirms delivery. Zibal credentials, payout capability, external Bazaar/Myket API permissions, secure object storage, and operational dispute-resolution screens must be connected and tested before real sales are enabled.

### Database upgrade

New marketplace tables and product columns require a database migration on existing installations. Run `flask db migrate -m "marketplace commission reviews disputes stock"` and then `flask db upgrade` after installing requirements. Back up production data before applying migrations.

## Subscription checkout and wallet updates

The subscription page is available from the three-line navigation menu. The Pro plan starts at **309 Toman for 30 days**; 7, 14 and 21 day selections are prorated from that 30-day base price. Premium remains disabled until its price is configured by an authorized administrator. Prices and plan features are exposed through `/api/admin/subscription-plans` and can be updated by an authorized admin role.

To enable live Zibal checkout, set `ZIBAL_MERCHANT` in the deployment environment (never commit it to GitHub). Optional settings are `ZIBAL_API_BASE`, `AIMAX_PRO_PRICE_TOMAN` and `AIMAX_PREMIUM_PRICE_TOMAN`. Run `flask --app app init-db` once to create the database tables and seed the default plans. The checkout creates a pending transaction, redirects to Zibal, verifies the callback server-to-server, activates the subscription only after amount verification, and credits the platform owner's wallet ledger exactly once per transaction reference. A missing merchant credential intentionally leaves checkout unavailable rather than simulating payment.

Wallet withdrawal requests are supported for ordinary users and the platform owner. Requests reserve the available ledger balance and remain pending until an authorized administrator marks them paid or rejected. Bank transfers are not automatically sent by this application; an approved request still requires an actual bank payout process. Rejected requests are refunded to the wallet ledger. Admin actions are recorded in the audit log.

New database tables introduced by this update: `subscription_plans` and `withdrawal_requests`. For an existing deployment, run the project's database migration workflow if configured, or run the `init-db` command to create missing tables. Back up the database before schema changes.
