-- queries.sql - Aadukalam Sports Arena (Task 1)
-- AI-assisted (Claude Code)

-- Q1: Active courts, most expensive first (ties by id)
SELECT id, name, sport, price_per_hour
FROM courts
WHERE is_active = 1
ORDER BY price_per_hour DESC, id;

-- Q2: Bookings on 2026-12-12 with status 'booked', sorted by court id then start_hour
SELECT b.id AS booking_id,
       c.name AS court_name,
       u.name AS customer_name,
       b.start_hour,
       b.hours
FROM bookings b
JOIN courts c ON c.id = b.court_id
JOIN users u ON u.id = b.user_id
WHERE b.status = 'booked'
  AND b.play_date = '2026-12-12'
ORDER BY c.id, b.start_hour;

-- Q3: Every active court with its number of 'booked' bookings and revenue
-- The status test is in the ON clause (not WHERE) so courts with no booked bookings stay in the result.
SELECT c.name AS court_name,
       COUNT(b.id) AS bookings,
       COALESCE(SUM(b.amount), 0) AS revenue
FROM courts c
LEFT JOIN bookings b ON b.court_id = c.id AND b.status = 'booked'
WHERE c.is_active = 1
GROUP BY c.id, c.name
ORDER BY revenue DESC, c.id;

-- Q4: Each customer with at least one 'booked' booking: count and total spent
SELECT u.name,
       COUNT(b.id) AS bookings,
       SUM(b.amount) AS total_spent
FROM users u
JOIN bookings b ON b.user_id = u.id
WHERE b.status = 'booked'
GROUP BY u.id, u.name
ORDER BY total_spent DESC, u.id;

-- Q5: Clash check - 'booked' bookings on court 1 on 2026-12-12 overlapping 19:00-21:00
-- Overlap: the booking starts before 21 AND ends after 19 (end = start_hour + hours).
SELECT id, start_hour, hours
FROM bookings
WHERE court_id = 1
  AND play_date = '2026-12-12'
  AND status = 'booked'
  AND start_hour < 21
  AND start_hour + hours > 19
ORDER BY start_hour;
