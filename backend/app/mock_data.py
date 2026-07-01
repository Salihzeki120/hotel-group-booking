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


def mock_booking(client_reference: str) -> dict:
    return {
        "booking": {
            "reference": "DEMO-REF-0001",
            "clientReference": client_reference,
            "status": "CONFIRMED",
            "totalNet": "925.00",
            "currency": "EUR",
        }
    }
