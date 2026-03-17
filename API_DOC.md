# Sonic Game API 
Base URL: https://interviews-api.sonic.game
WebSocket URL: wss://interviews-api.sonic.game

---

## REST API (Total 5 Endpoints)
### 1. GET /market
**Description**: Get market overview data
**Parameters**: None
**Response 200**:
{
  "marketCap": number,
  "volume24h": number,
  "price": number,
  "change24h": number
}

---

### 2. GET /transactions
**Description**: Get recent transaction list
**Parameters**:
- limit (query, optional, default=20, max=100)
- offset (query, optional, default=0)
**Response 200**:
{
  "data": Transaction[],
  "total": number,
  "limit": number,
  "offset": number
}

---

### 3. GET /transactions/{signature}
**Description**: Get transaction detail by signature
**Parameters**: signature (path, required)
**Response 200**: Transaction object
**Response 404**: Not found

---

### 4. GET /holders
**Description**: Get top holders
**Parameters**:
- limit (query, optional, max=100)
**Response 200**: Holder[]

---

### 5. GET /stats
**Description**: Get platform statistics
**Parameters**: None
**Response 200**:
{
  "totalUsers": number,
  "totalTransactions": number,
  "active24h": number
}

---

## WebSocket API
### 1. /ws (Market Real-time Feed)
**Message Types**:
- hello: server handshake
- ping: client send → server pong
- pong: response
- market: real-time market data
**Fields**: sequence (must increment)

### 2. /ws/stream (Solana Transaction Stream)
**Subscribe Filter**:
{ "action": "subscribe", "types": ["buy", "sell"], "slots": [latest] }
**Message**: transaction with slot, signature, type
**Rule**: Slots must be in ascending order
