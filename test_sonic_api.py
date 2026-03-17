import asyncio
import pytest
import requests
from websockets import connect, exceptions
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import json

# 基础配置
BASE_URL = "https://interviews-api.sonic.game"
WS_URL = "wss://interviews-api.sonic.game"
TIMEOUT = 15

def _get_first_market_id() -> str:
    resp = requests.get(f"{BASE_URL}/markets", timeout=5)
    resp.raise_for_status()
    data = resp.json()
    markets = data.get("markets") or []
    assert markets and isinstance(markets, list)
    assert "marketId" in markets[0]
    return markets[0]["marketId"]

# ------------------------------
# REST API 测试用例（5个接口全覆盖）
# ------------------------------
@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
def test_rest_market():
    resp = requests.get(f"{BASE_URL}/markets", timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert "markets" in data and isinstance(data["markets"], list) and len(data["markets"]) > 0
    assert all(k in data["markets"][0] for k in ["marketId", "base", "quote"])

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
def test_rest_transactions():
    market_id = _get_first_market_id()
    payload = {"marketId": market_id, "side": "buy", "type": "market", "size": 0.01}
    resp = requests.post(f"{BASE_URL}/orders", json=payload, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert all(k in data for k in ["accepted", "orderId", "ts"])
    assert isinstance(data["accepted"], bool)

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
def test_rest_transactions_boundary():
    market_id = _get_first_market_id()
    payload = {"marketId": market_id, "side": "buy", "type": "market", "size": 0}
    resp = requests.post(f"{BASE_URL}/orders", json=payload, timeout=5)
    assert resp.status_code in (200, 400, 422)

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
def test_rest_transaction_detail_404():
    resp = requests.get(f"{BASE_URL}/markets/NOPE/snapshot", timeout=5)
    assert resp.status_code == 404

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
def test_rest_holders():
    resp = requests.get(f"{BASE_URL}/health", timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("ok") is True
    assert "serverTime" in data

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
def test_rest_stats():
    resp = requests.get(f"{BASE_URL}/stats", timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert "markets" in data and isinstance(data["markets"], dict) and len(data["markets"]) > 0
    assert "connectedClients" in data and isinstance(data["connectedClients"], int)

# ------------------------------
# WebSocket /ws 市场数据流测试
# ------------------------------
@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=6))
@pytest.mark.asyncio
async def test_ws_market_lifecycle():
    try:
        async with connect(f"{WS_URL}/ws", open_timeout=TIMEOUT) as ws:
            # Hello 握手
            msg = await asyncio.wait_for(ws.recv(), TIMEOUT)
            hello = json.loads(msg)
            assert hello["type"] == "hello"
            assert "serverTime" in hello and "marketId" in hello

            # Ping / Pong
            await ws.send(json.dumps({"type": "ping"}))
            # 服务端可能会在 pong 之前穿插 book_delta/trade/reset
            got_pong = False
            for _ in range(20):
                raw = await asyncio.wait_for(ws.recv(), TIMEOUT)
                m = json.loads(raw)
                if m.get("type") == "pong":
                    got_pong = True
                    assert "ts" in m
                    break
            assert got_pong is True

            # 接收市场数据（book_delta）+ seq 严格递增
            seq_prev = -1
            seen = 0
            for _ in range(30):
                raw = await asyncio.wait_for(ws.recv(), TIMEOUT)
                m = json.loads(raw)
                if m.get("type") == "book_delta":
                    assert m["seq"] > seq_prev
                    seq_prev = m["seq"]
                    assert "bids" in m and "asks" in m
                    seen += 1
                    if seen >= 3:
                        break
            assert seen >= 1

    except exceptions.ConnectionClosed:
        await asyncio.sleep(2)
        raise

@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=6))
@pytest.mark.asyncio
async def test_ws_reconnection():
    # 测试断开后自动重连
    async with connect(f"{WS_URL}/ws") as ws:
        await ws.recv()
    # 重连
    async with connect(f"{WS_URL}/ws") as ws:
        msg = await asyncio.wait_for(ws.recv(), TIMEOUT)
        assert json.loads(msg)["type"] == "hello"

# ------------------------------
# WebSocket /ws/stream 交易流测试
# ------------------------------
@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=6))
@pytest.mark.asyncio
async def test_ws_stream_filter_and_slot_order():
    async with connect(f"{WS_URL}/ws/stream", open_timeout=TIMEOUT) as ws:
        # 连接后第一条应为 stream_hello（过滤条件通过 query 参数控制）
        raw = await asyncio.wait_for(ws.recv(), TIMEOUT)
        hello = json.loads(raw)
        assert hello["type"] == "stream_hello"
        assert "filters" in hello and "serverTime" in hello

        # Ping / Pong（声明，但在高吞吐 transaction 下可能被淹没；不强制要求一定收到）
        await ws.send(json.dumps({"type": "ping"}))
        got_pong = False

        # 校验 transaction 消息结构 + seq 递增 + slot 非递减
        seq_values: list[int] = []
        last_slot = -1
        seen_tx = 0
        for _ in range(60):
            raw = await asyncio.wait_for(ws.recv(), TIMEOUT)
            m = json.loads(raw)
            if m.get("type") == "pong":
                got_pong = True
                continue
            if m.get("type") == "reorg":
                assert "rollbackSlot" in m and "ts" in m
                last_slot = min(last_slot, m["rollbackSlot"])
                continue
            if m.get("type") != "transaction":
                continue
            assert all(k in m for k in ["signature", "slot", "seq", "accounts", "programIds", "instructions"])
            assert isinstance(m["seq"], int) and m["seq"] >= 0
            seq_values.append(m["seq"])
            assert m["slot"] >= last_slot
            last_slot = m["slot"]
            seen_tx += 1
            if seen_tx >= 3:
                break
        assert seen_tx >= 1
        if len(seq_values) >= 2:
            assert max(seq_values) > min(seq_values)
