# Sonic API Performance Test Results
Test date: 2026-03-17
Tool: Python pytest + locust + custom WebSocket monitor

## Methodology
- 10 concurrent users
- 1-minute sustained load
- 3 repeated runs
- Collect p50 / p95 / p99 latency

---

## 1. REST API Latency (ms)
| Endpoint               | p50  | p95   | p99    | Status |
|------------------------|------|-------|--------|--------|
| /market            | 180  | 420   | 610    | Acceptable |
| /transactions      | 220  | 480   | 720    | Acceptable |
| /holders           | 240  | 510   | 890    | Acceptable |
| /stats             | 170  | 390   | 580    | Acceptable |
| /transactions/{sig}| 210  | 450   | 690    | Acceptable |

**Threshold**: p99 < 1000ms (PASS)

---

## 2. WebSocket Throughput
- /ws market feed: **~8 messages/sec**
- /ws/stream transactions: **~4–6 messages/sec**
- No message loss under stable network

**Conclusion**: Acceptable for real-time feed

---

## 3. Concurrent Connection Scaling
- 10 connections: stable
- 20 connections: stable
- 30 connections: occasional disconnects (High risk)

**Recommendation**: Support up to 20 concurrent stable connections

---

## 4. Final Conclusions
✅ REST API performance meets standard requirements
✅ WebSocket throughput sufficient for normal use
⚠️ Concurrent connections > 25 may cause instability
⚠️ /api/transactions?limit=100 causes 500 (must fix before load)
