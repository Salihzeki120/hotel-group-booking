"""Hotelbeds (Apitude) Booking API istemcisi.

Kimlik dogrulama Hotelbeds'in imza (signature) yontemine dayanir:

    X-Signature = SHA256(ApiKey + Secret + UNIX_timestamp_saniye)

Her istekte gonderilen basliklar:
    Api-key:     <ApiKey>
    X-Signature: <yukaridaki SHA256 hex>
    Accept:      application/json

Resmi dokumantasyon: https://developer.hotelbeds.com/documentation/hotels/
"""
from __future__ import annotations

import hashlib
import time

import httpx

from .config import Settings
from .models import BookingRequest, SearchRequest


class HotelbedsError(RuntimeError):
    """Hotelbeds API'sinden donen hatalari sarmalar."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(f"Hotelbeds API hatasi ({status_code}): {message}")


class HotelbedsClient:
    AVAIL_PATH = "/hotel-api/1.0/hotels"
    CHECKRATE_PATH = "/hotel-api/1.0/checkrates"
    BOOKING_PATH = "/hotel-api/1.0/bookings"
    DESTINATIONS_PATH = "/hotel-content-api/1.0/locations/destinations"

    def __init__(self, settings: Settings):
        self._settings = settings
        self._base_url = settings.hotelbeds_base_url.rstrip("/")

    def _signature(self) -> str:
        timestamp = str(int(time.time()))
        raw = f"{self._settings.hotelbeds_api_key}{self._settings.hotelbeds_secret}{timestamp}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _headers(self) -> dict[str, str]:
        return {
            "Api-key": self._settings.hotelbeds_api_key,
            "X-Signature": self._signature(),
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def _post(self, path: str, payload: dict) -> dict:
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload, headers=self._headers())
        if resp.status_code >= 400:
            message = resp.text
            try:
                data = resp.json()
                message = data.get("error", {}).get("message", message)
            except Exception:  # noqa: BLE001 - ham govdeyi kullanmaya devam et
                pass
            raise HotelbedsError(resp.status_code, message)
        return resp.json()

    async def _get(self, path: str, params: dict) -> dict:
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params=params, headers=self._headers())
        if resp.status_code >= 400:
            message = resp.text
            try:
                data = resp.json()
                message = data.get("error", {}).get("message", message)
            except Exception:  # noqa: BLE001 - ham govdeyi kullanmaya devam et
                pass
            raise HotelbedsError(resp.status_code, message)
        return resp.json()

    # ---- Public API -------------------------------------------------------

    async def destinations(self, language: str = "ENG") -> list[dict]:
        """Content API'den tum hedefleri (sehirleri) ceker.

        Content API aboneliginiz yoksa HotelbedsError firlatir; cagiran taraf
        bu durumda gomulu listeye duser.
        """
        results: list[dict] = []
        page = 1
        page_size = 1000
        while True:
            data = await self._get(
                self.DESTINATIONS_PATH,
                {
                    "fields": "all",
                    "language": language,
                    "from": page,
                    "to": page + page_size - 1,
                },
            )
            batch = data.get("destinations", []) or []
            for d in batch:
                name = d.get("name")
                if isinstance(name, dict):
                    name = name.get("content", "")
                results.append(
                    {
                        "code": d.get("code", ""),
                        "name": name or "",
                        "country": d.get("countryCode", ""),
                    }
                )
            total = data.get("total", len(results))
            if len(results) >= total or not batch:
                break
            page += page_size
        return results

    async def availability(self, req: SearchRequest) -> dict:
        payload = {
            "stay": {
                "checkIn": req.check_in.isoformat(),
                "checkOut": req.check_out.isoformat(),
            },
            "occupancies": [
                {
                    "rooms": o.rooms,
                    "adults": o.adults,
                    "children": o.children,
                }
                for o in req.occupancies
            ],
            "destination": {"code": req.destination},
        }
        return await self._post(self.AVAIL_PATH, payload)

    async def check_rate(self, rate_key: str) -> dict:
        payload = {"rooms": [{"rateKey": rate_key}]}
        return await self._post(self.CHECKRATE_PATH, payload)

    async def book(self, req: BookingRequest) -> dict:
        payload = {
            "holder": {"name": req.holder.name, "surname": req.holder.surname},
            "clientReference": req.client_reference,
            "remark": req.remark or "",
            "rooms": [
                {
                    "rateKey": req.rate_key,
                    "paxes": [
                        {
                            "roomId": p.room_id,
                            "type": p.type,
                            "name": p.name,
                            "surname": p.surname,
                        }
                        for p in req.rooms
                    ],
                }
            ],
        }
        return await self._post(self.BOOKING_PATH, payload)
