# AIMAX Marketplace implementation status

## Implemented in this build
- Three seller-selectable channels: internal AIMAX catalog, external store publication request, and direct customer request.
- Seller product submission and pending moderation status.
- Public catalog shows only approved products selected for internal sale.
- Buyer purchase intent creates a pending-payment order; it does not charge the buyer.
- Cafe Bazaar and Myket publication request tracking; no claim of external submission.
- Direct custom project request intake.
- Admin moderation endpoints and dashboard for products and publication statuses.
- Seller activity view for products, orders, direct requests and publication requests.
- Role checks on administrative endpoints and owner checks on publication requests.

## Not implemented / requires external setup
- Payment provider checkout and signed callback verification.
- Actual money collection, refunds, seller wallet ledger, commissions and bank withdrawals.
- Official Cafe Bazaar/Myket upload/publishing API credentials and review process.
- Secure product file uploads, virus scanning, paid download authorization and automatic delivery.
- Escrow, dispute resolution, ratings, analytics and complete tax/legal workflows.

## Verification
- Python syntax compilation: passed.
- JavaScript syntax check: passed.
- ZIP integrity: checked at packaging.
- Flask runtime/API tests: not run because Flask and Flask-SQLAlchemy are not installed in the build environment.
- Render deployment: not performed.
