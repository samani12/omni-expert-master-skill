# OMNI EXPERT business integrations

The API includes optional adapters for Google Business Profile, Meta Ads, Instagram professional accounts, and WhatsApp Cloud API. They are disabled until the corresponding secrets and resource IDs are configured.

## Security

- Store all values in Render/Hugging Face secret settings, never in Git or chat.
- Set a long random `OMNI_HOST_API_KEY`; the dashboard stores it in the current browser's local storage.
- Use HTTPS in production.
- Read endpoints require the OMNI bearer key.
- Google Business post creation requires both the bearer key and `X-Omni-Approval: APPROVE`.
- WhatsApp automatic replies are OFF by default. Only enable after verifying business opt-in, approved templates where required, webhook signature, and the response policy.
- Do not use a personal Meta token. Use a least-privilege system user or long-lived token with only the permissions needed.

## Dashboard and API

- Mobile dashboard: `/dashboard`
- Integration readiness: `GET /v1/integrations/status`
- Meta campaigns: `GET /v1/integrations/meta/campaigns`
- Instagram professional profile: `GET /v1/integrations/instagram/profile`
- Google Business reviews: `GET /v1/integrations/google-business/reviews`
- Google Business local post: `POST /v1/integrations/google-business/posts` (requires explicit approval header)
- WhatsApp webhook verification and events: `GET/POST /webhooks/whatsapp`

All read API requests use `Authorization: Bearer YOUR_OMNI_HOST_API_KEY`.

## Google Business Profile

1. Create or select a Google Cloud project and enable the Business Profile APIs available to the account.
2. Configure OAuth consent and an OAuth client. Request the Business Profile management scope.
3. Obtain a refresh token for the Google account that manages the verified M3alem-pro location.
4. Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN`.
5. Set `GOOGLE_BUSINESS_LOCATION` to the exact resource name, e.g. `accounts/123456789/locations/987654321`.
6. Confirm the account has API access/approval; OAuth credentials alone do not guarantee Business Profile API eligibility.

## Meta Ads and Instagram

1. Create a Meta app and add the Marketing API and Instagram Graph API products as applicable.
2. Use a professional Instagram account connected to a Facebook Page.
3. Generate a token for the correct Business portfolio/ad account and request only the permissions required for reporting.
4. Set `META_ACCESS_TOKEN`, `META_AD_ACCOUNT_ID` (format `act_...`), and `INSTAGRAM_BUSINESS_ACCOUNT_ID`.
5. Set `META_GRAPH_VERSION` to a currently supported Graph API version.
6. The current adapter is read-only for campaigns and profile metrics. It does not edit budgets or launch ads.

## WhatsApp Cloud API

1. Create a Meta app and add WhatsApp.
2. Configure a WhatsApp Business Account and phone number in Meta.
3. Set `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`, and `META_APP_SECRET`.
4. Set the webhook callback URL to `https://YOUR_HOST/webhooks/whatsapp`, subscribe to the `messages` field, and use the same verify token.
5. Test inbound events with `WHATSAPP_AUTO_REPLY=false` first. Confirm signature verification and message parsing.
6. Only after the business has verified consent, customer support hours, escalation and approved-template rules, set `WHATSAPP_AUTO_REPLY=true`.

## Deployment

Add the variables to the hosting provider's secret/environment settings and redeploy. Never commit a populated `.env`. Check `/health`, then open `/dashboard` and enter the API key. A channel shows Ready only when its required variables are present; this is configuration readiness, not proof that the remote provider has accepted the token. Test each read endpoint before enabling any write workflow.

## Current limits

- Meta Ads campaign reporting and Instagram profile reads are implemented; campaign edits and ad publishing are not.
- Google Business review reads and local post creation are implemented; the Google API project must have access to the relevant APIs.
- WhatsApp text webhook handling and optional text replies are implemented. Media, interactive messages, templates, contact sync and CRM assignment are not included yet.
- The integration status endpoint checks configured values only. Provider authentication is confirmed only by calling that provider's endpoint.
