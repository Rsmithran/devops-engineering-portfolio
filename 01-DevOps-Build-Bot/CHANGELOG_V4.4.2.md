# BuildBot V4.4.2 — UI Stabilization / Demo Fix

This release is intentionally conservative: the Jenkins build/orchestration path is preserved. Changes are limited to presentation, diagnostics, and notification configuration handling needed for the demo.

## Fixed

- Chat transcript now renders above the composer; the composer remains at the bottom instead of appearing above the conversation.
- First prompt and its response are rendered in the same Streamlit run.
- Build submission shows an immediate progress spinner while Jenkins/GitHub network work completes.
- Completed live-build cards prominently show artifact download controls.
- Jenkins artifact-directory links remain available even if local artifact staging is unavailable.
- Jenkins history rows now expose direct build and artifact links for successful builds.
- Notification results are visibly shown as SENT/FAILED in the live card.
- Google Chat is automatically considered enabled when a webhook URL is configured, even if an old `.env` still has `GOOGLE_CHAT_ENABLED=false`.
- Diagnostics now explicitly reports whether the webhook is configured and keeps the safe webhook test available.

## Preserved

- Four repository mappings.
- Four Jenkins jobs.
- Branch validation.
- Multi-repository requests.
- Jenkins queue/build polling.
- Live console tracking.
- Abort/cancel lifecycle.
- Artifact staging logic.
- Google Chat dispatch implementation.
- SQLite request history.

## V4.4.3 UI stabilization
- Chat composer moved outside the two-column workspace so Streamlit docks it at the bottom.
- Conversation is rendered from session state and rerun once after submission; first and subsequent messages remain visible.
- Live panel now shows only the newest active Jenkins request, ordered by immutable `created_at`, so polling cannot reshuffle old cards.
- Terminal builds are removed from the live-status surface; the newest terminal result is shown only when no build is active.
- Successful results re-read Jenkins archived artifacts and provide actual Streamlit download buttons, with Jenkins links as fallback.
- Notification state is displayed on the latest terminal result; Google Chat diagnostics are explicit.
- Jenkins/build/orchestration provisioning was not changed.
