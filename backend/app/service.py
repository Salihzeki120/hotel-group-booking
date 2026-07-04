"""Is mantigi katmani.

Demo/gercek mod secimini yapar, Hotelbeds ham cevaplarini uygulama
modellerine donusturur ve grup rezervasyonu (10+ oda) kurallarini uygular.
"""
from __future__ import annotations

from .config import Settings
from .destinations import search_bundled
from .hotelbeds import HotelbedsClient, HotelbedsError
from .mock_data import mock_availability, mock_booking, mock_check_rate
from .models import (
    BookingRequest,
    HotelResult,
    RateOption,
    SearchRequest,
    SearchResponse,
)


def _to_float(value: object, default: float = 0.0) -> float:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _to_int(value: object, default: int = 0) -> int:
    try:
        return int(float(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _map_hotel(raw: dict) -> HotelResult:
    rates: list[RateOption] = []
    available_rooms = 0
    for room in raw.get("rooms", []) or []:
        room_name = room.get("name", "")
        for rate in room.get("rates", []) or []:
            rooms = _to_int(rate.get("rooms"), 0)
            available_rooms += rooms
            rates.append(
                RateOption(
                    rate_key=rate.get("rateKey", ""),
                    room_name=room_name,
                    board_name=rate.get("boardName", ""),
                    rooms=rooms,
                    net=_to_float(rate.get("net")),
                    currency=raw.get("currency", "EUR"),
                    cancellation_policies=rate.get("cancellationPolicies", []) or [],
                )
            )
    return HotelResult(
        code=_to_int(raw.get("code")),
        name=raw.get("name", ""),
        category=raw.get("categoryName"),
        destination_name=raw.get("destinationName"),
        zone_name=raw.get("zoneName"),
        min_rate=_to_float(raw.get("minRate")),
        max_rate=_to_float(raw.get("maxRate")),
        currency=raw.get("currency", "EUR"),
        available_rooms=available_rooms,
        rates=rates,
    )


# Content API'den cekilen tum hedef listesi (surec boyunca bir kez onbelleklenir).
_LIVE_DESTINATIONS: list[dict] | None = None


class BookingService:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._client = None if settings.demo_mode else HotelbedsClient(settings)

    @property
    def demo_mode(self) -> bool:
        return self._settings.demo_mode

    async def search_destinations(self, query: str, limit: int = 10) -> list[dict]:
        """Sehir/kod arar. CANLI modda Content API'yi dener, olmazsa gomulu listeye duser."""
        global _LIVE_DESTINATIONS
        if not query or not query.strip():
            return []

        if not self.demo_mode and self._client is not None:
            try:
                if _LIVE_DESTINATIONS is None:
                    _LIVE_DESTINATIONS = await self._client.destinations()
                q = query.strip().casefold()
                matches = [
                    d
                    for d in _LIVE_DESTINATIONS
                    if q in (d.get("name", "").casefold())
                    or (d.get("code", "").casefold()).startswith(q)
                ]
                if matches:
                    return matches[:limit]
            except HotelbedsError:
                # Content API abonelgi yoksa gomulu listeye duseriz.
                pass

        return search_bundled(query, limit)

    def ensure_group_size(self, total_rooms: int) -> None:
        """Grup rezervasyonu icin minimum oda kuralini zorunlu tutar."""
        minimum = self._settings.min_rooms
        if total_rooms < minimum:
            raise ValueError(
                f"Bu bir grup/toplu rezervasyon sistemidir; en az {minimum} oda "
                f"talep edilmelidir. Talep edilen: {total_rooms}."
            )

    async def search(self, req: SearchRequest) -> SearchResponse:
        req.validate_dates()
        self.ensure_group_size(req.total_rooms)

        if self.demo_mode:
            raw = mock_availability(req.destination, req.total_rooms)
        else:
            assert self._client is not None
            raw = await self._client.availability(req)

        hotels_block = raw.get("hotels", {}) or {}
        raw_hotels = hotels_block.get("hotels", []) or []
        hotels = [_map_hotel(h) for h in raw_hotels]
        # Grup talebini karsilamaya yetecek musait odasi olanlari one al.
        hotels = [h for h in hotels if h.available_rooms >= req.total_rooms]
        hotels.sort(key=lambda h: h.min_rate)

        return SearchResponse(
            demo_mode=self.demo_mode,
            total_rooms_requested=req.total_rooms,
            check_in=req.check_in,
            check_out=req.check_out,
            hotels=hotels,
        )

    async def check_rate(self, rate_key: str) -> dict:
        if self.demo_mode:
            return mock_check_rate(rate_key)
        assert self._client is not None
        return await self._client.check_rate(rate_key)

    async def book(self, req: BookingRequest) -> dict:
        total_rooms = len({p.room_id for p in req.rooms})
        self.ensure_group_size(total_rooms)
        if self.demo_mode:
            return mock_booking(
                req.client_reference,
                rate_key=req.rate_key,
                total_rooms=total_rooms,
                holder_name=req.holder.name,
                holder_surname=req.holder.surname,
                check_in=req.check_in or "",
                check_out=req.check_out or "",
            )
        assert self._client is not None
        return await self._client.book(req)
