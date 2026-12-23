# AIMAX — Product Requirements Baseline

This is the consolidated product acceptance baseline derived from the owner's AIMAX requirements and prior branch analysis. It preserves scope; it does not imply implementation.

## Brand and experience
- Deep black foundation, clearly visible royal dark purple, neon/ice blue accents, soft glow and dimensional square/cube-inspired icons.
- Use the owner's supplied AIMAX logo asset when recovered from the approved source; do not invent a replacement.
- Mobile-first responsive layout for phone, tablet and desktop.
- English default, complete Persian translation and RTL; English LTR. Locale switching must not alter layout identity.
- Home includes the logo, hamburger navigation, search, notifications, account, “What ideas do you have?”, AI Chat, all tool categories, Explore AIMAX, Market, recent projects/activity and templates.
- Every tool has its own page, specialist assistant, inputs, settings, results, progress, errors and status.

## Navigation
Account; Home; All AI Tools; My Projects; AIMAX Market; Activity & History; Subscription Plans; Wallet/Income; Transactions; Payment Methods; Credit Center; Support AI; Contact Administrator; Notifications; Help; AIMAX Academy; Command Center; AI Assistant Manager; Template Gallery; Live Activity; Creator Profile; Settings; Language/Appearance; Admin Panel; Sign Out.

## Tool experience
Tool settings are capability-aware and tool-specific. Where applicable: prompt and custom instructions, multiple weighted styles/genres, quality tier, 2D/3D/Auto, platform/format, uploads, model choice, credit estimate, preview, revisions, save, versions, history, export and job progress. Never show a setting as active if the selected provider/model cannot honor it.

## Accounts and roles
Guest users may explore but must authenticate before real generation, AI chat, saving, buying, selling or account operations. Preserve a pending action through sign-in. Roles: Owner, Admin, Support, Moderator, Finance and User; enforce permissions on the server. Include registration, login, logout, account recovery, profile, sessions, activity and preferences.

## Projects and files
Projects support creation, type, autosave, versions, restore, rename, confirmed delete, folders, search, assets, exports, sharing/team collaboration and cross-device sync. Production assets use private persistent object storage and authorized expiring links.

## AI models and providers
A central provider/model registry describes modality, capability, limits, formats, costs, privacy, timeout, retries and health. Route only to a model that supports the requested modality. Support fallback only between compatible models. Keep secrets server-side. Hoosha may provide image/video/music/speech when configured; text/code/research providers are separately configured. Do not pretend a text model generates media.

## Marketplace
AIMAX Market supports seller onboarding, seller profile, product submission, admin review before publication, categories, search, filters, reviews, offers, comparison sources, orders, disputes, digital delivery and settlement.
Seller routes: Internal AIMAX Market; Stores such as Cafe Bazaar/Myket only with authorized APIs/accounts (otherwise manual publishing instructions or external links); Direct customer orders.
Price comparison must show source, URL, currency, observation time and freshness. Never represent scraped/stale prices as live.
Separate listing, order, payment, fulfillment, dispute and settlement states.

## Subscription, credits and finance
Configurable Free/Pro/Premium plans and durations including 7, 14, 21, 30 and custom days. Renewal only with explicit consent. Credit Center supports admin-configured limits, usage, reservations and refunds.
Wallet and income are ledger-backed. Keep user wallet, seller payable, platform revenue and admin revenue distinct. Zibal requires server-side callback verification, amount/order matching and idempotency. No payment or payout is real until configured and end-to-end verified. Manual payout requires recorded human confirmation.

## Admin Command Center
Twenty areas: Dashboard; Users; Subscriptions; AI Tools; Appearance; AI Models & Providers; Credits & Limits; Payments & Gateway; Admin Wallet & Revenue; Market; Orders & Collaboration; Files & Exports; History & Memory; Notifications & Messages; Languages & Translations; Security & Access; Support & Reports; Infrastructure; Releases & Updates; General Settings & Audit.
Admin AI assistant uses allowlisted actions, least privilege, human confirmation for sensitive operations, immutable audit records, backups and rollback. It cannot grant itself privileges or bypass approval.

## Additional experiences
AIMAX Command Center; AI Assistant Manager; Template Gallery; Credit Center; AIMAX Academy; Live Activity; Creator Profile; Support Center with both immediate Support AI and Contact Administrator.

## Security, privacy and reliability
Secure password hashing, session rotation, CSRF, rate limits, validation, output encoding, SQL injection/XSS defenses, server-side RBAC, private files, secret management, audit logs, backups and restore drills. Health, legal, finance and defensive cybersecurity tools must apply domain safety boundaries.

## Platforms
Online-first shared backend/account for web, Android, Windows and Linux where supportable. All clients share projects, preferences, credits and history through authenticated APIs.

## Delivery truth
Every capability has a status: NOT_STARTED, PLANNED, IMPLEMENTED_UNTESTED, TESTED_SANDBOX, LIVE_VERIFIED or BLOCKED. A page, button, mock, route or unconfigured provider is not a working feature.
