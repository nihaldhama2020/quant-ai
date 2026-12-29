"""FastAPI endpoints for real-time public market status, snapshot, and WS fan-out."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from realtime.market_hub import market_hub

router = APIRouter(tags=["realtime-market-data"])


@router.get("/realtime/status")
def realtime_status():
    return market_hub.get_status()


@router.get("/realtime/snapshot")
def realtime_snapshot():
    return market_hub.get_snapshot()


@router.websocket("/ws/market")
async def ws_market_stream(websocket: WebSocket):
    """Push shared validated market events without opening per-user exchange sockets."""
    await websocket.accept()
    loop = asyncio.get_running_loop()
    queue = market_hub.subscribe(loop, maxsize=64)
    try:
        # Always send immediate honest snapshot + current connection status
        await websocket.send_json(market_hub.get_snapshot())
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15.0)
                await websocket.send_json(event)
            except asyncio.TimeoutError:
                # Heartbeat with current honest freshness status
                await websocket.send_json({"type": "heartbeat", **market_hub.get_status()})
    except WebSocketDisconnect:
        pass
    finally:
        market_hub.unsubscribe(queue)
