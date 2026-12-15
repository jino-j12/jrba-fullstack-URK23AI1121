# BUGS.md - the six quote bugs (T1 to T6)

The starter files `pricing.py` and `static/quote.js` were committed unchanged first, with all six bugs
still in them, so the history shows the before and the after:

| Starter file | Starter commit | Git blob (same as the PDF attachment) |
|---|---|---|
| `pricing.py` | `939180b` Add starter pricing.py (with bugs) | `837b3db5` |
| `static/quote.js` | `fa0fd3c` Add starter quote.js (with bugs) | `fc3f340f` |
| `tests/test_app.py`, `tests/quote.test.js`, `.github/workflows/tests.yml` | `db3de43` Add starter tests and GitHub Actions workflow | - |

Each bug was fixed in its own `Fix:` commit. The test and the fix are in the same commit, and each test was
run first and seen to fail on the buggy code.

| # | Ticket | Side (client / server / contract) | Cause in the code | Fix | Test that proves it |
|---|---|---|---|---|---|
| 1 | T1 | contract (fixed on the client) | `buildQuoteUrl` in `static/quote.js` sent the query key `start`, but the API contract names it `start_hour`, so the server answered 400 "Validation failed". | Key renamed to `start_hour` (commit `dca2927`). | `tests/quote.test.js` - "T1: buildQuoteUrl sends start_hour" |
| 2 | T2 | contract (fixed on the client) | `quoteSummary` in `static/quote.js` read `quote.total_amount`, a field the API never returns (it returns `total`), so the page showed "₹NaN". | Now reads `quote.total` (commit `4110dd6`). | `tests/quote.test.js` - "T2: quoteSummary shows the total from the API" |
| 3 | T3 | server | `is_peak` in `pricing.py` used `hour > PEAK_FROM`, so the 18:00 hour missed the +25% peak charge. | `hour >= PEAK_FROM` (commit `e590f71`). | `tests/test_app.py::test_t3_peak_pricing_starts_at_18_00` (Turf A, Saturday 18:00-20:00: 3776, was 3422) |
| 4 | T4 | server | `check_slot` in `pricing.py` used `start_hour + hours >= CLOSE_HOUR`, so a booking that ends exactly at 22:00 (for example the 21:00 slot) was refused. | `start_hour + hours > CLOSE_HOUR` (commit `7b0d166`). | `tests/test_app.py::test_t4_arena_can_be_booked_until_22_00` |
| 5 | T5 | server | `quote` in `pricing.py` computed GST as `int(subtotal * 18 / 100)`, which cuts 67.5 down to 67 instead of rounding half up. | `(subtotal * GST_PERCENT + 50) // 100`, whole-rupee arithmetic (commit `35a344e`). | `tests/test_app.py::test_t5_gst_rounds_half_up` (Cricket Net 19:00: GST 68, total 443, was 67 / 442) |
| 6 | T6 | client | `todayISO` in `static/quote.js` used `toISOString()`, which is the UTC date, so in India from 00:00 to 05:30 the date box showed yesterday's date. | Shift the time by the fixed +05:30 offset before reading the date (commit `68c6507`). | `tests/quote.test.js` - "T6: todayISO gives the Indian date" (20:00 UTC on 12 Dec gives 2026-12-13) |

## Notes

- The server is the only place that works out prices. The page only shows what `GET /api/quote` returns,
  and `POST /api/bookings` charges the same server-side quote.
- `formatRupees` was checked and is correct (it keeps the rupee sign and Indian grouping), so it is not a bug.
  A test documents that.
- These bugs were found and fixed with help from Claude Code, which ran the starter code to reproduce each
  one before it was changed. The AI log has the details.
