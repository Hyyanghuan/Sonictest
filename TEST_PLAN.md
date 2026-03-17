# Sonic Game API Test Plan
## 1. Basic Information
- **Test Object**: Sonic Game Public API (REST + WebSocket)
- **Test Type**: Functional Test, Integration Test, WebSocket Test, Edge Case Test
- **Test Cycle**: Iterative testing with API updates
- **Test Tool**: Python + pytest + websockets + requests
- **Report Format**: JUnit XML (machine-readable)

---

## 2. Scope
### 2.1 In Scope
✅ All 5 REST endpoints (happy path + error + boundary)
✅ WebSocket market feed (/ws)
  - Connection lifecycle (connect, hello, ping/pong, disconnect)
  - Data integrity (sequence, schema)
  - Reconnection handling
✅ Solana transaction stream (/ws/stream)
  - Connection + filter verification
  - Schema validation
  - Slot ordering verification
✅ Error code validation, parameter validation, boundary testing

### 2.2 Out of Scope
❌ Internal private APIs
❌ Frontend UI rendering
❌ Third-party service (Solana RPC) internal logic
❌ Load testing beyond burst tolerance
❌ Security penetration testing

---

## 3. Risk Analysis
| Risk Level | Risk Content | Impact | Mitigation |
|------------|-------------|--------|-------------|
| High | WebSocket intermittent disconnection / packet loss | Data loss, test failure | Automatic retry, heartbeat detection, sequence verification |
| High | Solana chain slot reorg / out-of-order transactions | Transaction stream validation failure | Add slot ordering check, reorg handling logic |
| High | API rate limit triggered | Request failure, test interruption | Add request delay, retry with exponential backoff |
| Medium | Schema change without notice | Test case failure | Strict JSON Schema validation |
| Medium | Ping/pong timeout | WebSocket disconnect | Heartbeat interval optimization |

---

## 4. Test Categories
### 4.1 Functional Testing
- REST API normal request & response
- Required parameters, optional parameters
- Correctness of returned data structure
- WebSocket message type & field validation

### 4.2 Integration Testing
- REST ↔ WebSocket data consistency
- /ws/stream filter rule matching
- Multi-interface collaborative verification

### 4.3 Performance Testing (Lightweight)
- WebSocket burst message tolerance
- API response time < 1s
- Concurrent connection stability

### 4.4 Edge Case Testing
- Empty parameters
- Invalid parameter type
- Boundary values (limit=0, limit=100)
- Invalid WebSocket message format
- Abnormal disconnection

---

## 5. Priority Matrix
### P0 (Must Pass - Blocking Release)
- All REST endpoints happy path
- WebSocket /ws connection + hello + ping/pong
- /ws/stream connection + valid transaction filter
- Core field schema validation

### P1 (Should Pass - Important)
- REST error cases (400/404/429)
- WebSocket reconnection
- Slot ordering verification
- Boundary parameter test

### P2 (Could Pass - Non-Blocking)
- Concurrent connections
- Extended long connection stability
- Uncommon edge error codes

---

## 6. Test Approach
### 6.1 Intermittent/Non-Deterministic Handling
- **Exponential backoff retry**: 3 retries for transient failures
- **Idempotent requests**: Avoid duplicate impact
- **Heartbeat monitor**: Auto-reconnect on ping/pong timeout
- **Sequence check**: Ensure no message loss
- **Soft assertion**: Do not abort entire test for single transient error
- **Stability check**: Wait for WebSocket stabilization before validation

### 6.2 Environment
- Base URL: https://interviews-api.sonic.game
- WebSocket: wss://interviews-api.sonic.game
- No authentication required (public API)

### 6.3 Exit Criteria
- All P0 cases passed
- P1 pass rate ≥ 95%
- No critical functional defects
- Test report generated successfully
