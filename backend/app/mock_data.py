"""Demo (mock) modda kullanilan ornek Hotelbeds cevaplari.

Bu veriler gercek Hotelbeds cevap yapisini taklit eder; boylece API anahtari
olmadan da tum akis (arama -> fiyat kontrolu -> rezervasyon) test edilebilir.
"""
from __future__ import annotations

from datetime import date


def _rate_key(hotel: int, room: str, idx: int) -> str:
    return f"DEMO|{hotel}|{room}|{idx}|{date.today().isoformat()}"


def mock_availability(destination: str, total_rooms: int) -> dict:
    """Istenen oda sayisini karsilayan sahte otel listesi uretir."""
    hotels = []
    samples = [
        ("Grand Bosphorus Hotel", "5 STARS", "Double Standard", "Half Board", 92.5, 140.0),
        ("City Center Suites", "4 STARS", "Twin Room", "Bed & Breakfast", 68.0, 110.0),
        ("Seaside Resort & Spa", "5 STARS", "Deluxe Sea View", "All Inclusive", 130.0, 210.0),
        ("Business Park Hotel", "4 STARS", "Superior Room", "Room Only", 55.0, 95.0),
    ]
    for i, (name, category, room_name, board, net, sell) in enumerate(samples, start=1):
        available = max(total_rooms + i * 3, 15)
        hotels.append(
            {
                "code": 1000 + i,
                "name": name,
                "categoryName": category,
                "destinationName": destination,
                "zoneName": "City Centre",
                "currency": "EUR",
                "minRate": f"{net:.2f}",
                "maxRate": f"{sell:.2f}",
                "rooms": [
                    {
                        "code": "DBL.ST",
                        "name": room_name,
                        "rates": [
                            {
                                "rateKey": _rate_key(1000 + i, "DBL.ST", 1),
                                "net": f"{net:.2f}",
                                "boardName": board,
                                "rooms": str(available),
                                "cancellationPolicies": [
                                    {
                                        "amount": f"{net:.2f}",
                                        "from": f"{date.today().isoformat()}T23:59:00+02:00",
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        )
    return {"hotels": {"hotels": hotels, "total": len(hotels)}}


def mock_check_rate(rate_key: str) -> dict:
    return {
        "hotel": {
            "rooms": [
                {
                    "rates": [
                        {
                            "rateKey": rate_key,
                            "net": "92.50",
                            "rateComments": "Demo modda fiyat dogrulandi.",
                            "rooms": "10",
                        }
                    ]
                }
            ]
        }
    }


_HOTELS_BY_CODE = {
    1001: ("Grand Bosphorus Hotel", "5 STARS", "Double Standard", "Half Board", 92.5),
    1002: ("City Center Suites", "4 STARS", "Twin Room", "Bed & Breakfast", 68.0),
    1003: ("Seaside Resort & Spa", "5 STARS", "Deluxe Sea View", "All Inclusive", 130.0),
    1004: ("Business Park Hotel", "4 STARS", "Superior Room", "Room Only", 55.0),
}


def _parse_rate_key(rate_key: str) -> tuple[int, str]:
    """DEMO|<code>|<room>|<idx>|<date> -> (code, room)."""
    parts = rate_key.split("|")
    code = 1001
    room = "DBL.ST"
    if len(parts) >= 3:
        try:
            code = int(parts[1])
        except (TypeError, ValueError):
            code = 1001
        room = parts[2]
    return code, room


def mock_booking(
    client_reference: str,
    *,
    rate_key: str = "",
    total_rooms: int = 10,
    holder_name: str = "",
    holder_surname: str = "",
    check_in: str = "",
    check_out: str = "",
) -> dict:
    """Gercek Hotelbeds cevabina benzeyen, dolu bir demo rezervasyon uretir."""
    code, room_code = _parse_rate_key(rate_key)
    name, category, room_name, board, net = _HOTELS_BY_CODE.get(
        code, _HOTELS_BY_CODE[1001]
    )
    rooms = max(int(total_rooms or 1), 1)
    total_net = round(net * rooms, 2)

    return {
        "booking": {
            "reference": "DEMO-REF-0001",
            "clientReference": client_reference,
            "creationDate": date.today().isoformat(),
            "status": "CONFIRMED",
            "holder": {"name": holder_name, "surname": holder_surname},
            "hotel": {
                "code": code,
                "name": name,
                "categoryName": category,
                "destinationName": "Istanbul",
                "zoneName": "City Centre",
                "checkIn": check_in,
                "checkOut": check_out,
                "rooms": [
                    {
                        "status": "CONFIRMED",
                        "code": room_code,
                        "name": room_name,
                        "rates": [
                            {
                                "net": f"{total_net:.2f}",
                                "boardName": board,
                                "rooms": rooms,
                                "adults": 2,
                                "children": 0,
                                "cancellationPolicies": [
                                    {
                                        "amount": f"{net:.2f}",
                                        "from": f"{date.today().isoformat()}T23:59:00+03:00",
                                    }
                                ],
                            }
                        ],
                    }
                ],
                "totalNet": f"{total_net:.2f}",
                "currency": "EUR",
                "supplier": {"name": "DEMO TEDARIKCI (mock)", "vatNumber": "0000000000"},
            },
            "invoiceCompany": {"company": "DEMO / HOTELBEDS S.L.U."},
            "totalNet": total_net,
            "pendingAmount": total_net,
            "currency": "EUR",
        }
    }
