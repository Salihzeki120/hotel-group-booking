"""Istek/cevap veri modelleri (Pydantic)."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, field_validator


class Occupancy(BaseModel):
    """Oda basina konaklayan kisi bilgisi.

    Hotelbeds `occupancies` yapisina birebir karsilik gelir.
    """

    rooms: int = Field(..., ge=1, description="Ayni tipteki oda sayisi")
    adults: int = Field(..., ge=1, description="Oda basina yetiskin sayisi")
    children: int = Field(0, ge=0, description="Oda basina cocuk sayisi")


class SearchRequest(BaseModel):
    """Otel musaitlik/fiyat arama istegi."""

    destination: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Hotelbeds hedef kodu (orn. IST=Istanbul, PMI=Mallorca)",
    )
    check_in: date = Field(..., description="Giris tarihi (YYYY-MM-DD)")
    check_out: date = Field(..., description="Cikis tarihi (YYYY-MM-DD)")
    occupancies: list[Occupancy] = Field(..., min_length=1)

    @field_validator("destination")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()

    @property
    def total_rooms(self) -> int:
        return sum(o.rooms for o in self.occupancies)

    def validate_dates(self) -> None:
        if self.check_out <= self.check_in:
            raise ValueError("Cikis tarihi giris tarihinden sonra olmalidir.")


class RateOption(BaseModel):
    """Bir otel icin fiyat/oda secenegi."""

    rate_key: str
    room_name: str
    board_name: str
    rooms: int
    net: float
    currency: str
    cancellation_policies: list[dict] = Field(default_factory=list)


class HotelResult(BaseModel):
    """Arama sonucundaki tek bir otel."""

    code: int
    name: str
    category: str | None = None
    destination_name: str | None = None
    zone_name: str | None = None
    min_rate: float
    max_rate: float
    currency: str
    available_rooms: int
    rates: list[RateOption] = Field(default_factory=list)


class SearchResponse(BaseModel):
    demo_mode: bool
    total_rooms_requested: int
    check_in: date
    check_out: date
    hotels: list[HotelResult]


class CheckRateRequest(BaseModel):
    rate_key: str


class Holder(BaseModel):
    name: str
    surname: str


class Pax(BaseModel):
    room_id: int = Field(..., ge=1)
    type: str = Field("AD", description="AD=yetiskin, CH=cocuk")
    name: str
    surname: str


class BookingRequest(BaseModel):
    holder: Holder
    rate_key: str
    rooms: list[Pax] = Field(..., min_length=1)
    client_reference: str = "GROUP-BOOKING"
    remark: str | None = None
    # Yalnizca demo voucher gosterimi icin; gercek Hotelbeds cagrisinda kullanilmaz.
    check_in: str | None = None
    check_out: str | None = None
