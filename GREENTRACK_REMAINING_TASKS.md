# GreenTrack Remaining Tasks

## Production blockers

- Configure and validate a Plant.id key only in deployment secrets; the current code is NOT CONFIGURED and returns observation-only records when no provider is available.
- Configure HTTPS, CORS origins and a secret manager for deployment.
- Add an Alembic migration workflow before evolving PostgreSQL or shared SQLite production schemas.
- Configure private cloud image storage and virus/content scanning before public use.
- Add rate limiting, refresh-token revocation, email verification and a supported password-reset workflow.

## Data and workflow completion

- Add interactive Leaflet/Map boundary editing, multi-point boundaries, enclosure area and plantation locations.
- Expand land assessment with erosion, vegetation, drainage, sunlight, season, soil pH and restoration-priority scoring.
- Add formal individual plant and QR/batch models, with sapling history and unique plant identities.
- Add height, leaf and growth-chart fields and dedicated before/after comparison reports.
- Add planting task assignment, priorities, photographs and completion confirmation fields.
- Add user-selectable monthly/yearly PDF reports and expense/maintenance CSV exports.
- Complete Kannada translations for every form, report, notification and validation message.
- Add automated frontend tests and browser/mobile responsiveness tests.

## Verification policy

Do not mark AI, weather, cloud storage or PDF export complete until credentials and real end-to-end provider tests are present. The existing PDF implementation must be regression-tested with reportlab installed and report output reviewed.
