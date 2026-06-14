import asyncio
import logging
import time
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger("MelekCore")

class EventBus:
    """
    Asenkron Pub/Sub veriyolu.
    Modüller birbirine doğrudan bağımlı olmadan iletişim kurar.

    Kullanım:
        bus = EventBus()
        await bus.subscribe("adim_tamamlandi", callback_fn)
        await bus.publish("adim_tamamlandi", {"step": 1, "result": ...})
    """

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._history:     List[Dict[str, Any]]      = []

    async def subscribe(self, event: str, callback: Callable) -> None:
        self._subscribers.setdefault(event, []).append(callback)
        log.debug(f"[EventBus] Abone → '{event}' :: {callback.__name__}")

    async def unsubscribe(self, event: str, callback: Callable) -> None:
        if event in self._subscribers:
            self._subscribers[event] = [
                cb for cb in self._subscribers[event] if cb != callback
            ]

    async def publish(self, event: str, payload: Any = None) -> None:
        entry = {"event": event, "payload": payload, "ts": time.time()}
        self._history.append(entry)
        log.debug(f"[EventBus] Yayın → '{event}'  payload={str(payload)[:120]}")
        for cb in self._subscribers.get(event, []):
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(payload)
                else:
                    cb(payload)
            except Exception as exc:
                log.error(f"[EventBus] Callback hatası ({cb.__name__}): {exc}")

    def get_history(self, event_filter: Optional[str] = None) -> List[Dict]:
        if event_filter:
            return [e for e in self._history if e["event"] == event_filter]
        return list(self._history)
