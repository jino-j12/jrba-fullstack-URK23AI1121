process.env.TZ = "Asia/Kolkata";   // the arena is in India - set this before any Date is used
const test = require("node:test");
const assert = require("node:assert");
const q = require("../static/quote.js");

test("slotLabel shows 12 PM for noon", () => {
  assert.strictEqual(q.slotLabel(12), "12 PM");
});

// AI-assisted (Claude Code)
test("T1: buildQuoteUrl sends start_hour, as the API contract says", () => {
  assert.strictEqual(
    q.buildQuoteUrl(1, "2026-12-12", 18, 2),
    "/api/quote?court_id=1&date=2026-12-12&start_hour=18&hours=2"
  );
});

// AI-assisted (Claude Code)
test("T2: quoteSummary shows the total from the API (field total)", () => {
  const quote = { lines: [{ hour: 18, rate: 1600 }, { hour: 19, rate: 1600 }], subtotal: 3200, gst: 576, total: 3776 };
  assert.strictEqual(q.quoteSummary(quote), "2 hours: ₹3,200 + GST ₹576 = ₹3,776");
  const one = { lines: [{ hour: 19, rate: 375 }], subtotal: 375, gst: 68, total: 443 };
  assert.strictEqual(q.quoteSummary(one), "1 hour: ₹375 + GST ₹68 = ₹443");
});

test("formatRupees keeps the rupee sign and Indian grouping", () => {
  assert.strictEqual(q.formatRupees(3540), "₹3,540");
  assert.strictEqual(q.formatRupees(125000), "₹1,25,000");
});

// AI-assisted (Claude Code)
test("T6: todayISO gives the Indian date, not the UTC date", () => {
  // 20:00 UTC on 12 Dec is 01:30 on 13 Dec in India.
  assert.strictEqual(q.todayISO(new Date("2026-12-12T20:00:00Z")), "2026-12-13");
  // 18:29 UTC is still 23:59 on the same day in India.
  assert.strictEqual(q.todayISO(new Date("2026-12-12T18:29:00Z")), "2026-12-12");
  // Midday needs no shift.
  assert.strictEqual(q.todayISO(new Date("2026-12-12T06:00:00Z")), "2026-12-12");
});
