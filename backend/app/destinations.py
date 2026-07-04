"""Hedef (sehir) listesi ve arama yardimcilari.

Hotelbeds musaitlik sorgusu 3 harfli bir **destination kodu** ister (orn.
Istanbul -> IST). Kullanici sehir adini yazdiginda dogru kodu bulabilmek icin
buraya populer hedeflerin kucuk bir listesi gomulmustur (DEMO modda ve Content
API erisiminiz yoksa kullanilir).

CANLI modda, Hotelbeds **Content API** aktifse gercek/tam hedef listesi
oradan cekilir (bkz. hotelbeds.py -> destinations()).
"""
from __future__ import annotations

import unicodedata

# (kod, sehir adi, ulke)
BUNDLED_DESTINATIONS: list[dict[str, str]] = [
    # --- Turkiye ---
    {"code": "IST", "name": "Istanbul", "country": "Turkiye"},
    {"code": "AYT", "name": "Antalya", "country": "Turkiye"},
    {"code": "BJV", "name": "Bodrum", "country": "Turkiye"},
    {"code": "ADB", "name": "Izmir", "country": "Turkiye"},
    {"code": "DLM", "name": "Dalaman / Mugla", "country": "Turkiye"},
    {"code": "ESB", "name": "Ankara", "country": "Turkiye"},
    {"code": "GZP", "name": "Alanya / Gazipasa", "country": "Turkiye"},
    {"code": "NAV", "name": "Kapadokya / Nevsehir", "country": "Turkiye"},
    {"code": "TZX", "name": "Trabzon", "country": "Turkiye"},
    {"code": "ASR", "name": "Kayseri", "country": "Turkiye"},
    # --- Ispanya ---
    {"code": "PMI", "name": "Palma de Mallorca", "country": "Ispanya"},
    {"code": "BCN", "name": "Barcelona", "country": "Ispanya"},
    {"code": "MAD", "name": "Madrid", "country": "Ispanya"},
    {"code": "AGP", "name": "Malaga / Costa del Sol", "country": "Ispanya"},
    {"code": "IBZ", "name": "Ibiza", "country": "Ispanya"},
    {"code": "ALC", "name": "Alicante / Benidorm", "country": "Ispanya"},
    {"code": "TCI", "name": "Tenerife", "country": "Ispanya"},
    {"code": "LPA", "name": "Gran Canaria", "country": "Ispanya"},
    {"code": "VLC", "name": "Valencia", "country": "Ispanya"},
    {"code": "SVQ", "name": "Sevilla", "country": "Ispanya"},
    # --- Avrupa ---
    {"code": "LON", "name": "Londra", "country": "Birlesik Krallik"},
    {"code": "PAR", "name": "Paris", "country": "Fransa"},
    {"code": "NCE", "name": "Nice / Cote d'Azur", "country": "Fransa"},
    {"code": "ROM", "name": "Roma", "country": "Italya"},
    {"code": "MIL", "name": "Milano", "country": "Italya"},
    {"code": "VCE", "name": "Venedik", "country": "Italya"},
    {"code": "FLR", "name": "Floransa", "country": "Italya"},
    {"code": "AMS", "name": "Amsterdam", "country": "Hollanda"},
    {"code": "BER", "name": "Berlin", "country": "Almanya"},
    {"code": "MUC", "name": "Munih", "country": "Almanya"},
    {"code": "VIE", "name": "Viyana", "country": "Avusturya"},
    {"code": "PRG", "name": "Prag", "country": "Cekya"},
    {"code": "LIS", "name": "Lizbon", "country": "Portekiz"},
    {"code": "FAO", "name": "Algarve / Faro", "country": "Portekiz"},
    {"code": "ATH", "name": "Atina", "country": "Yunanistan"},
    {"code": "HER", "name": "Girit / Heraklion", "country": "Yunanistan"},
    {"code": "RHO", "name": "Rodos", "country": "Yunanistan"},
    # --- Orta Dogu / diger ---
    {"code": "DXB", "name": "Dubai", "country": "BAE"},
    {"code": "AUH", "name": "Abu Dhabi", "country": "BAE"},
    {"code": "DOH", "name": "Doha", "country": "Katar"},
    {"code": "CAI", "name": "Kahire", "country": "Misir"},
    {"code": "RAK", "name": "Marakes", "country": "Fas"},
    # --- Amerika ---
    {"code": "NYC", "name": "New York", "country": "ABD"},
    {"code": "MIA", "name": "Miami", "country": "ABD"},
    {"code": "LAX", "name": "Los Angeles", "country": "ABD"},
    {"code": "LAS", "name": "Las Vegas", "country": "ABD"},
    {"code": "CUN", "name": "Cancun", "country": "Meksika"},
]


def _normalize(text: str) -> str:
    """Turkce/aksanli karakterleri sadelestirip kucuk harfe cevirir."""
    text = text.replace("ı", "i").replace("İ", "i")
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
    return ascii_text.casefold().strip()


def search_bundled(query: str, limit: int = 10) -> list[dict[str, str]]:
    """Gomulu listeyi sehir adi veya koda gore filtreler."""
    q = _normalize(query)
    if not q:
        return []
    starts: list[dict[str, str]] = []
    contains: list[dict[str, str]] = []
    for dest in BUNDLED_DESTINATIONS:
        name_n = _normalize(dest["name"])
        code_n = dest["code"].casefold()
        if name_n.startswith(q) or code_n.startswith(q):
            starts.append(dest)
        elif q in name_n:
            contains.append(dest)
    return (starts + contains)[:limit]
