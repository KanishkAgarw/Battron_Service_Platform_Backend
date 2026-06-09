# Battron Frontend — API Integration Copy-Paste Prompt

Copy everything below the line into your frontend AI chat or handoff doc.  
**No backend code is included — integration instructions only.**

---

## START PROMPT (copy from here)

You are integrating the Battron battery-repair job-card frontend with an existing FastAPI backend. Wire all data through the API below. Do not use localStorage for jobs, drafts, or auth. The backend is the single source of truth for scoring, readonly field recalculation, and persistence.

### Connection basics

- Base URL: http://localhost:8000/api/v1
- Health check (no auth): GET http://localhost:8000/health — returns status ok
- Interactive API docs: http://localhost:8000/docs
- Content-Type for JSON bodies: application/json
- Auth header on protected routes: Authorization: Bearer followed by the access_token
- CORS is enabled on the backend; point your frontend env at the base URL above

### Error format (all failed requests)

Every error returns JSON with two fields: detail (human-readable message) and code (machine-readable string, may be null). Common codes: INVALID_CREDENTIALS, UNAUTHORIZED, EMAIL_ALREADY_EXISTS, NO_DRAFT, NOT_FOUND, VALIDATION_ERROR, FORBIDDEN.

On 401, clear the stored token and redirect to login. On 422 validation errors, detail may be a list of field errors.

### Date and string conventions

- Job date-in and date-out fields use ISO local datetime strings: YYYY-MM-DDTHH:MM (example: 2026-05-31T14:30)
- Invoice date uses YYYY-MM-DD
- Job number jcno format is BTN-{yyMMdd}-{100–999}; the server generates jcno on create — never invent it on the client
- Select placeholders in forms use the em dash character "—" for empty/default options (subsystem, rootcause, outcome, reachedfull)
- Most JobFields values are strings even when numeric; send and display them as strings
- Readonly fields (sag, dvbms, soh, sohbefore, sohafter, sohgain, warrstatus, dvbefore, dvafter, tat, finrange) are computed by the server — display them from API responses but do not treat client-side calc as authoritative

---

### Authentication

**Register (public)**  
POST /api/v1/auth/register  
Body: name (1–120 chars), email, password (minimum 8 characters)  
Success 201: same shape as login — access_token, token_type bearer, expires_in seconds, user object with email, name, role  
New users always get role technician.  
Error 400 code EMAIL_ALREADY_EXISTS if email is taken.

**Login**  
POST /api/v1/auth/login  
Body: email, password  
Success 200: access_token, token_type bearer, expires_in seconds, user with email, name, role (admin or technician)  
Error 401 code INVALID_CREDENTIALS

**Logout**  
POST /api/v1/auth/logout with Bearer token  
Success 204 empty body — delete token client-side; JWT is stateless

**Current user**  
GET /api/v1/auth/me with Bearer token  
Success 200: email, name, role, logged_in_at (UTC ISO datetime from token issue time)  
Use on app load to restore session; use for protected routes guard

**Frontend auth flow**  
Registration page → register endpoint → store access_token and user → main app  
Login page → login endpoint → store token and user  
Protected routes → attach Bearer token → on 401 go to login  
Logout → call logout endpoint then clear storage

---

### Reference data (dropdowns and chips)

GET /api/v1/meta/options — no auth required  
Returns lists: complaints, visual, visual_safety (subset that triggers safety cap), actions, channel, financed, chemistry, reached_full, subsystem, root_cause, outcome  
Load once after login or on app init; use for chip pickers and select inputs  
Chip labels in JobCard must match these strings exactly when sending complaints, visual, and actions arrays

---

### JobCard document shape (core payload)

Every job save/load uses a JobCard object with these parts:

**fields** — flat object of scalar form fields (all strings unless noted):  
jcno, datein, dateout, channel, tech, cust, mobile, vreg, vmodel, financed, lender, loanid, bbrand, chem, volt, ah, config, cellqty, bms, serial, invdate, age, origwarr, warrstatus (readonly), repkm, complaintNotes, restv, loadv, sag (readonly), chgv, soc, bmssoh, cyclesbms, mincellv, maxcellv, dvbms (readonly), maxtemp, faultcodes, chgcur, chgtime, reachedfull, dischcur, measah, soh (readonly), dischtime, cutoff, dvbefore (readonly), dvafter (readonly), baltime, subsystem, rootcause, sohbefore (readonly), sohafter (readonly), sohgain (readonly), fault (diagnosis notes), tat (readonly), finah, finrange (readonly), newprice, charges, warrgiven, outcome, verdict

**complaints** — array of complaint chip label strings  
**visual** — array of visual inspection chip label strings  
**actions** — array of action chip label strings  
**parts** — array of objects each with b brand, s spec, q qty, p position  
**cb** — array of per-cell voltage strings (before balancing)  
**ca** — array of per-cell voltage strings (after balancing)

**JobCardComputed wrapper** — returned after save/recalc:  
job (full JobCard with updated readonly fields), status ("Draft" or "Done"), done (boolean)  
Status Done when both datein and dateout are set and turnaround time is zero or positive

---

### Jobs — draft workflow (replaces localStorage btn_current)

**Create new job card**  
POST /api/v1/jobs with Bearer token  
Body optional: partial fields object (e.g. tech name only)  
Success 201: job JobCard, status Draft, done false  
Server assigns jcno and default datein; replaces any previous in-progress draft for this user

**Get current draft**  
GET /api/v1/jobs/current with Bearer token  
Success 200: JobCardComputed  
Error 404 code NO_DRAFT

**Autosave draft (debounce ~250ms)**  
PUT /api/v1/jobs/current with Bearer token  
Body: full JobCard  
Success 200: JobCardComputed with server-recalculated readonly fields

**Clear draft before New card**  
DELETE /api/v1/jobs/current with Bearer token  
Success 204

**New card button flow**  
DELETE /jobs/current then POST /jobs

---

### Jobs — saved cards (leads / job list)

**List all saved jobs (paginated)**  
GET /api/v1/jobs with Bearer token  
Query params: search optional string, status optional Draft or Done, page default 1, page_size default 50 max 200  
Success 200: items array of Lead objects, stats object total/done/draft counts, total, page, page_size  
Note: ephemeral in-progress drafts (not yet saved by jcno) do not appear in this list

**Lead list item fields**  
jcno, customer, mobile, vehicle, reg, channel, status Draft or Done, soh display string with percent, score number, grade letter, grade_color hex, complaints comma-separated, date_in display string en-IN style, technician name

**Get one saved job**  
GET /api/v1/jobs/{jcno} with Bearer token  
Success 200: JobCardComputed

**Save job (ActionBar Save button)**  
PUT /api/v1/jobs/{jcno} with Bearer token  
Body: full JobCard — fields.jcno must match URL jcno  
Success 200: job JobCardComputed, total_saved total job count  
Error 400 code VALIDATION_ERROR if jcno mismatch

**Delete job**  
DELETE /api/v1/jobs/{jcno} with Bearer token  
Success 204

---

### Leads dashboard (thin wrapper)

GET /api/v1/leads with Bearer token  
Query: search, status Draft or Done  
Success 200: items Lead array, stats LeadListStats  
Same Lead shape as job list; use for dashboard table. Either /leads or /jobs list is fine; /leads returns all matches without pagination wrapper beyond default page size

---

### Battron Score modal

**Score from saved job**  
GET /api/v1/jobs/{jcno}/score with Bearer token  
Success 200 ScoreResult: soh number, dv millivolts or null, score 0–100, grade A B C or D, grade_color hex, resale formatted string, fit_for_resale boolean, safety boolean, range string, underwriting object with text and flag ok warn bad, resale_flag object with text and flag ok bad, outcome_line string

**Live preview while editing (no save)**  
POST /api/v1/jobs/score/preview with Bearer token  
Body: full JobCard  
Success 200: same ScoreResult shape  
Do not duplicate score math on frontend; always use these endpoints

---

### Share helpers (optional — backend builds WhatsApp text)

GET /api/v1/jobs/{jcno}/share/job — returns whatsapp_url and text for job card summary  
GET /api/v1/jobs/{jcno}/share/score — returns whatsapp_url and text for score summary  
Frontend may still open wa.me client-side using the returned text or url

---

### Screen-to-endpoint mapping

| Frontend screen / action | API |
|--------------------------|-----|
| Register page | POST /auth/register |
| Login page | POST /auth/login |
| Logout | POST /auth/logout + clear token |
| Protected route / session restore | GET /auth/me |
| Load dropdowns and chips | GET /meta/options |
| Dashboard list | GET /leads or GET /jobs |
| Dashboard search/filter | query params search and status |
| Open lead from list | GET /jobs/{jcno} |
| New job card | DELETE /jobs/current then POST /jobs |
| Job form autosave | PUT /jobs/current debounced |
| Save button | PUT /jobs/{jcno} |
| Battron Score button (saved) | GET /jobs/{jcno}/score |
| Battron Score modal (live) | POST /jobs/score/preview |
| Share job / score | GET share endpoints or use returned text |

---

### Integration rules (must follow)

1. Never compute score, sag, soh, delta-V, warranty text, TAT, or range on the client for persistence — send raw inputs; display server-returned readonly strings.
2. Always send the complete JobCard on PUT current and PUT jcno, not partial patches.
3. Store access_token securely (memory or httpOnly cookie pattern per your stack); attach to every protected request.
4. Handle expires_in from login/register; refresh by re-login when expired (no refresh-token endpoint yet).
5. jcno in URL and body must match on save.
6. Chip arrays use label strings from meta/options, not numeric ids.
7. After register or login, persist user.name, user.email, user.role for UI; role admin vs technician for any future admin-only UI.
8. OpenAPI spec at /docs is the live contract if any field names differ — prefer /docs for exact request/response shapes.

### Out of scope on backend (do not call)

No refresh token endpoint. No user profile update endpoint yet. No file upload. Admin user creation is via backend seed env vars, not public register (register always creates technician).

Implement API client layer, auth context, typed interfaces matching shapes above, error handling with code field, loading and error states per screen, and replace all localStorage job/auth persistence with these endpoints.

## END PROMPT
