# M22 — Accessibility & Multilingual Learning

## Goal
Implement user-persisted accessibility preferences (font size scale, high contrast / reduced motion) and multilingual UI translation packs (`en`, `ta`, `hi`) with careful technical-term fidelity.

## Schema Extensions (`0014_user_a11y_locale`)
- `user_accessibility_prefs` (`id`, `user_id` unique, `locale` [`en | ta | hi`], `font_scale` [`100 | 112 | 125`], `high_contrast`, `reduced_motion`, `screen_reader_hints`, `updated_at`)

## Frontend
- `frontend/src/i18n/translations.ts` (`en`, `ta`, `hi` packs) + `LocaleAccessibilityProvider` persisting preferences via `/api/v1/preferences/accessibility` and applying `document.documentElement.lang` + font-size CSS custom properties.

## Acceptance Criteria
- Switching between English, Tamil, and Hindi updates core navigation, labels, and accessibility controls live and persists across refresh.
