# Evaluation: alma-letters

> **IDs in this file are placeholders** (this skills library is public). If `$ALMA_FIXTURES` is set, it points to the owner's private map from each placeholder to the real Alma Sandbox record; use it to re-run a check, and never write a real ID back here.

- **Date:** 2026-11-24
- **Reviewer:** agent, from repo evidence (not an independent validation; no new Sandbox calls)
- **Source:** TAU-Alma-letters, branch `dev`: `docs/alma-xslt-findings.md` (each finding there
  carries its own evidence), `CLAUDE.md`, `docs/verification-protocol.md`
- **Baseline test (skill absent, 2026-11-24):** a fresh agent answered 5 letter questions.
  Wrong or missing: the language fields (named `preferred_language` only; missed the multi-valued
  `languages/string` and the RS case), reading components through the API ("no endpoint for
  components"), and the upload-time template check. Right: Sandbox refresh reverts uploads.

Verdicts: **repo-verified** (proven in the TAU work; evidence named) · **unverified**.

| ID | Claim | Verdict | Evidence (in alma-xslt-findings.md unless noted) |
|---|---|---|---|
| L-01 | `GET conf/letters/{code}` returns XSL + `update_date`, `updated_by`, `customized` | repo-verified | `tools/letter_prod_snapshot.py`; 2026-06-25 prod snapshot |
| L-02 | Components are readable by full code, e.g. `footer.xsl` | repo-verified | CLAUDE.md layout section; prod reconcile of footer/header |
| L-03 | Alma validates all call-template targets at upload; libxslt is lazy | repo-verified | New Gen upload error 2026-06-30 |
| L-04 | A Sandbox refresh reverts every uploaded XSL | repo-verified | New Gen 2026-08-12 (`signature` not defined) |
| L-05 | footer.xsl needs style.xsl | repo-verified | same upload error; `check_templates.py` |
| L-06 | New-Gen letters resolve `xsl:include` | repo-verified | New Gen upload error referencing a footer-internal template |
| L-07 | Editor round-trip adds a trailing space per line | repo-verified | New Gen prod deploy 2026-08-13 (+1,025 bytes) |
| L-08 | Upload takes effect after 20 to ~50 min | repo-verified | trial RTL experiments 2026-11-09 |
| L-09 | `languages/string` is multi-valued config, not the letter language | repo-verified | fingerprints (Borrowing Activity, User Notifications, DD) |
| L-10 | RS letters often have no user-language field | repo-verified | General Message fingerprint |
| L-11 | Language precedence user_preferred_language → preferred_language → languages/string | repo-verified | fingerprints (circulation, RS, acquisitions) |
| L-12 | Hebrew recipient: rtl placeholder + left/right mirroring | repo-verified | trial RTL bisect 2026-11-09 (SB, Outlook) |
| L-13 | `user/library_code` can be a `##` list; signature = sender | repo-verified | all-libs DD fingerprint; local render (5 blocks) |
| L-14 | DD responsible library = `organization_unit/org_scope/library_id` | repo-verified | 2 DD fingerprints |
| L-15 | `user/default_language`, `request/language` as language sources | unverified | mapping CSV only |
| L-16 | Purpose of `user_preferred_language_original_value` | unverified | — |
| L-17 | almaapitk `get_letter` / `list_letters` read letters; JSON wraps fields as `{"value": ...}`, XSL under `xsl` | repo-verified | TAU-Alma-letters tools switched to almaapitk 0.7.0, 2026-11-25: read-only production GETs, output byte-identical to the previous raw-HTTP tools |
| L-18 | `GET conf/letters` is unpaged (all letters in one call) | repo-verified | same run: one call returned every letter; almaapitk issue #139 (Sandbox) |
| L-19 | Letter PUT is XML-only (`60105` for JSON); full replace | unverified here | almaapitk issue #114 and `update_letter` docstring; not re-tested for this skill |
| L-20 | `400`/`40166411` on `GET conf/letters/{code}` means the code is not one Alma has; a repo file name can differ from the code | repo-verified | read-only production GETs, 2026-11-25: the misnamed code returned 400 and was absent from the list; the letter's real code returned XSL equal to the repo file |
| L-21 | New Gen letter: `/notification_data/type` names the event; a title alert is `RIALTO_TITLE_ALERT` | repo-verified (title alert only) | TAU title-alert sample fingerprint (`docs/fingerprints/UserNotificationsLetterNG.md`); Ex Libris Support answer, Dec 2026 |
| L-22 | The other 22 `type` values Ex Libris listed (`JOB_COMPLETED`, `ANALYTICS_SHARED`, `RIALTO_*`, `EBA_*`, `USER_TAG_IN_COMMENT`); list may be incomplete | unverified (vendor-stated) | Ex Libris Support answer, Dec 2026; full list in TAU-Alma-letters `docs/reference/ng-notification-types.md`; no TAU XML seen yet |
| L-23 | A bare `type` test is empty in a template matching `/` | repo-verified | lxml (libxslt) render 2026-12-08: bare `type` → default branch, `/notification_data/type` → alert branch; TAU letter's main template matches `/` (`xslt/NotificationsNgLetter.xsl`) |
| L-24 | Courtesy letter: loans in `notification_data/item_loans/item_loan` with `title`, `item_description`, `barcode`, `library_name`, `new_due_date_str`, `renew_status` | repo-verified | TAU `xslt/FulUserLoansCourtesyLetter.xsl` reads these fields; repo copy equals the production snapshot of 2026-11-10 (normalized) |
| L-25 | When the Courtesy letter is sent (nightly job; renewal rule not met or block; Short Loan Letter for short loans; Automatic Loans Renew Notice on success) | vendor-stated | Ex Libris "Configuring Alma Letters", Courtesy Letter and Automatic Loans Renew Notice entries (checked 2026-12-21) |
| L-26 | `renew_status` values = the renewal status code list on that page | vendor-stated (field name not on the page) | same page, checked 2026-12-21; owner accepted the list as the answer, no Ex Libris case opened |
| L-27 | Whether `renew_status` holds message text or the numeric code, and whether it is translated | unverified | no Courtesy XML sample examined yet |
