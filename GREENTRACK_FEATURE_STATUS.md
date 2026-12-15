# GreenTrack Feature Status

Status values: PASS, PARTIAL, FAIL, NOT CONFIGURED, NOT TESTED.

| Feature | Status | Evidence / limitation |
|---|---|---|
| Landing page and navigation | PASS | React landing page with vision, mission, features and login routes |
| Registration and login | PASS | Argon2, JWT, username/email login and public user role |
| Admin authentication | PASS | Environment bootstrap, role enforcement and admin login |
| Forgot password | PARTIAL | No email reset workflow; UI directs users to administrator reset |
| User dashboard | PASS | Database-backed land, sapling, survival, maintenance and project metrics |
| Land registration | PASS | CRUD for registered land and coordinates |
| Land assessment | PARTIAL | Condition, soil, water and description fields exist; formal assessment/report scores are incomplete |
| GPS boundary mapping | PARTIAL | GPS coordinates can be captured manually; interactive boundary drawing and area enclosure are not implemented |
| Soil and water assessment | PARTIAL | Core fields are stored and affect plantation suggestions |
| Plantation layout | PASS | Transparent heuristic preview, spacing, plant count and saved plans |
| Species recommendation | PARTIAL | Configurable local heuristic data; expert verification is required |
| Individual/batch sapling tracking | PARTIAL | Sapling totals and survival records exist; individual QR identities do not |
| Survival tracking | PASS | Validated cohort counts, replacement counts and below-80% alerts |
| Maintenance scheduling | PASS | Add, list, overdue/upcoming state and confirmed completion |
| Growth observations | PARTIAL | Observation journal and photos; height trend and before/after reporting are incomplete |
| Plant health analysis | PARTIAL | Optional Plant.id integration; uncertain results are labelled for expert review |
| Before/after gallery | PARTIAL | Photo uploads and observation history exist; dedicated comparison timeline is incomplete |
| Weather integration | NOT CONFIGURED | No reliable weather API is configured |
| Budget and expenses | PASS | User expense CRUD, categories, project/land links and admin listing |
| Projects and volunteers | PASS | Project join, volunteer registration and admin project/event management |
| PDF and CSV reports | PARTIAL | Personal PDF and survival CSV; monthly/yearly/maintenance exports remain partial |
| Admin dashboard | PASS | Platform totals and role-protected record views |
| Complete admin sidebar scope | PARTIAL | Core user, land, plan, survival, maintenance, volunteer, project and reports views exist |
| Login activity | PASS | Success/failure/logout events, browser header and admin filtering/search |
| English/Kannada | PARTIAL | Language toggle and core navigation/dashboard translations; full form/report translation remains incomplete |
| Responsive UI | PASS | Mobile sidebar, responsive grids and Vite/Tailwind build |
| PostgreSQL and migrations | PARTIAL | SQLAlchemy URL supports PostgreSQL; production migration tooling is not included |
| Automated testing | PASS | Backend workflow tests; frontend test runner is NOT CONFIGURED |
