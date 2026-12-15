# GreenTrack Advanced Features Test Report

Date: 2026-12-15

| Feature | Status | Evidence / notes |
|---|---|---|
| User registration | PASS | Existing and automated API tests pass. |
| User login | PASS | Username and email login tested. |
| Admin login | PASS | Role-protected admin login tested. |
| Administrator credential verification | PASS | The configured administrator email completed an admin login with the new password; an invalid password was rejected. |
| Login activity storage | PASS | Successful, failed and logout events are stored; passwords/tokens are not. |
| User-wise activity records | PASS | Backend stores user activity and admin profile returns it. |
| Plant image upload | PASS | MIME and 5 MB restrictions tested by the existing API suite. |
| Image storage | PASS | Images are stored in the configured local upload directory with account-specific filenames. |
| Plant disease analysis integration | PARTIAL | A genuine Plant.id adapter exists and results are only accepted from the configured provider. Live API credentials and live provider responses were not configured/tested. |
| GPS permission handling | PARTIAL | Browser permission flow, manual coordinates and village/district fields are implemented; browser permission behavior was not live-device tested. |
| GPS location storage | PASS | Observation GPS fields and owned `PlantLocation` records are persisted. |
| Map marker display | PARTIAL | Owned location API exists, but no external map tiles/library marker UI is included. |
| Plant history | PASS | Observation history is user-owned and date ordered. |
| User-wise photo gallery | PARTIAL | Owned `PlantImage` API and records are implemented; a dedicated gallery route may still require visual product hardening. |
| Individual PDF report | PASS | Server-side PDF and personal report JSON endpoints are implemented. |
| Admin user profile | PASS | A server-protected nine-area profile endpoint is implemented; it aggregates user, land, plantation, survival, disease, maintenance, report and project data. |
| Admin login monitoring | PASS | Server-protected login table exposes success/failure and device browser fields. |
| User data isolation | PASS | Existing ownership tests pass; location, photo and observation queries are filtered by owner. |
| Unauthorized access prevention | PASS | Admin role checks and user ownership checks pass automated tests. |
| Database persistence | PASS | SQLAlchemy models and SQLite migrations persist records across normal application startup. |
| Mobile responsiveness | PARTIAL | Existing Tailwind responsive workspace and navigation build; no physical-device test was run. |
| Database migrations for advanced models | PARTIAL | `create_all` plus targeted SQLite column migrations are used; production migrations should use Alembic. |
| Admin advanced analytics | PARTIAL | Real registered-user, login, land, photo, disease, attention and report totals are returned; chart UI is not fully wired for every new metric. |

## Validation

- Backend tests: 7 passed.
- Frontend production build: PASS.
- Live disease provider: NOT CONFIGURED / NOT TESTED.
- Live GPS device permission: NOT TESTED.
- Live external map: NOT CONFIGURED.
- PDF generation: PASS when `reportlab` is installed in backend requirements.
