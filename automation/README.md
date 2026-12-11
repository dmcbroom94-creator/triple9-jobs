# Daily vacancy refresh

The `Triple 9 daily jobs` GitHub Actions workflow is configured for **05:10 Europe/London**, every day. GitHub may start runs late or disable schedules after a long period of repository inactivity. The live homepage and jobs pages load the repository-root `jobs.json` directly; the separate cPanel task publishes changes under `site/`.

## Current coverage

The readers currently cover a selected set of vacancies from:

- Police Oleeo boards (22 tenants, widened 11 Dec 2026), scanned in parallel by host group with unchanged 10s per-host pacing.
- EngageATS boards: Cleveland Police and North Yorkshire Police (11 Dec 2026).
- Oracle HCM Recruiting sites: West Midlands Police, South Yorkshire Police and Civil Nuclear Constabulary (officer + staff sites) (11 Dec 2026).
- Kent + Essex Police (SAP SuccessFactors, shared `company=kentpolice` tenant) are NOT collected: `career2.successfactors.eu/robots.txt` (checked 11 Dec 2026) is `User-agent: * / Disallow: / / Disallow: /*company / Allow: /login`, so the SAP XML listing feed and advert pages cannot be fetched under this project's robots-honouring rule. Revisit only with the forces'/SAP's permission or a robots change; the `st` token on advert URLs is a further unresolved risk.
- British Transport Police's vacancies board.
- NHS Jobs' employer feeds E0059, C9335, C9202, C9242, C9247 and C9308, restricted to selected emergency/ambulance and custody medical roles, plus the hospital trusts C9298, C9419, C9356, C9190, C9389, C9377, C9272, C9421, C9423, C9349 and C9196, restricted to a narrow allowlist of admin, support, porter, reception and call-handler roles, plus clinical roles (nurses, doctors and paramedics — see below) — all surfaced as civilian jobs with the `medical` area. Clinical titles exclude training/teaching/research/recruitment posts (lecturer, educator, student, apprentice, research nurse — except student/trainee/apprentice paramedics, admitted 7 Dec 2026) and non-medical "consultant" titles (IT/technical/recruitment consultant, and consultant-grade allied health professionals/midwives — "consultant" admits doctor roles only); GP-practice and 111 paramedic roles stay out (community/remote posts, not ambulance jobs). Frontline paramedic/ECA/technician roles no longer need operational body text. Midwives and allied health professionals (physio, OT, radiographer, pharmacist) are not collected. The `MAX_CANDIDATES = 50` per-employer cap was measured against the widened filter on 7 Dec 2026: the busiest trust produced 28 candidates (Leeds), so the cap does not bind and was left unchanged.
- Ministry of Justice prison, probation and other selected justice roles.
- Adzuna's Jobs API (pilot): eleven keyword searches for transferable civilian roles (security officer, HGV driver, control room operator, dispatcher, facilities assistant, health and safety officer, plus paramedic, event paramedic, student paramedic, ambulance care assistant and emergency care assistant — added 7 Dec 2026, owner-approved, with a trainee-paramedic carve-out so the shared "apprentice" exclusion does not drop them). Needs `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` (GitHub Actions secrets; the adapter reports a failed source and makes no requests without them). Rate limits are 25 calls/minute, 250/day, 1000/week, 2500/month; the pilot uses eleven calls per run. Displayed Adzuna adverts must be labelled "Jobs by Adzuna" with a link to adzuna.co.uk, and predicted salaries are never published as the job's pay. Adzuna returns no closing date, so pilot adverts carry closes "See advert" and only adverts created within the last 14 days are included; they are not re-verified after first collection.

These are not comprehensive scans of every role at these organisations. The other employers already represented in `jobs.json` are **not** automatically refreshed by these readers. Additional source integrations need independent review and testing before they can be added. Some employer pages may fail or change. Existing listings from unverified sources are retained, and may be out of date; visitors should check the official employer advert.

The owner confirmed that the intended sources may be republished. `NHS_JOBS_PERMISSION_CONFIRMED=1` is a non-secret assertion of that permission, set only in the collection step; remove it if the permission is withdrawn. That confirmation was given for the original six NHS employers; the eleven hospital trusts added in December 2026 extend the same republication, so confirm the permission covers them before the first publish that includes their roles. The Adzuna free tier's commercial-use terms are ambiguous for an ongoing commercial job board (trial use beyond a 14-day validation period may need Adzuna's written consent); confirm with Adzuna before production use of the pilot. Ministry of Justice content covered by the Open Government Licence is credited on the jobs pages; some government content may have separate rights.

## Safety and maintenance

Each source adapter verifies individual vacancies and records the actual check timestamp. A partial or failed source does not establish that its other roles are closed. The merge keeps unrelated jobs, protects curated filters, validates official URLs, and prevents unexpectedly large removals. A valid individually verified item from a partial source can still be added, but is reported as partial. The feed's `updated` field means the **feed** was updated, not that every listing was rechecked. `sourceHealth` records the last attempt by source.

Closing dates are enforced on every run: a listing whose closing date has passed (UK date) is dropped from the published feed automatically, instead of relying on the source to remove it. Listings with no closing date (for example "Open – see force website") are kept, and the run log records how many were kept (`openEnded`) so they can be reviewed periodically. The live site also hides expired listings itself and can sort the feed by closing date, so a stale snapshot never shows a closed vacancy.

Collection and validation happen in an isolated staging file. The publisher checks for concurrent changes to the feed or automation, makes a commit containing only `jobs.json`, and uses a non-force push. If all sources fail with no validated vacancies, or validation or publication fails, the last published feed remains in place. GitHub notification delivery depends on the repository owner's notification settings; there is no separate missed-run monitor.

View or disable the workflow under **GitHub → Actions → Triple 9 daily jobs**. A manual run defaults to a dry run; select `publish` only to make it write the feed. Each run's summary shows source-level results; a partial result is not full coverage. The workflow uses a short-lived `GITHUB_TOKEN`, not a stored personal access token.

Local offline checks:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/automation" python3 -m unittest discover -s automation/tests -p 'test_*.py'
bash automation/tests.sh
```

The readers are intentionally bounded and honour their recorded source access policies and robots rules. Check source terms, health, selectors and permissions when maintaining them. When a source's web layout changes, repair and test its adapter rather than silently treating inaccessible jobs as closed.
