"""GET /clinic response (OAS ClinicProfile)."""

from __future__ import annotations

from pydantic import BaseModel

from app.knowledge.clinic_loader import ClinicProfile as ClinicProfileRecord


class OpeningHours(BaseModel):
    day: str
    closed: bool
    open: str | None
    close: str | None


class Doctor(BaseModel):
    name: str
    role: str


class ServiceCategory(BaseModel):
    name: str
    treatments: list[str]


class ClinicProfile(BaseModel):
    name: str
    taglines: list[str]
    founded: int | None
    doctor: Doctor
    address: str
    phones: list[str]
    whatsapp: str
    timezone: str
    hours: list[OpeningHours]
    service_categories: list[ServiceCategory]
    booking_methods: list[str]
    website_highlights: list[str]

    @classmethod
    def from_record(cls, p: ClinicProfileRecord) -> ClinicProfile:
        return cls(
            name=p.name,
            taglines=list(p.taglines),
            founded=p.founded,
            doctor=Doctor(name=p.doctor_name, role=p.doctor_role),
            address=p.address,
            phones=list(p.phones),
            whatsapp=p.whatsapp,
            timezone=p.timezone,
            hours=[
                OpeningHours(day=h.day, closed=h.closed, open=h.open, close=h.close)
                for h in p.hours
            ],
            service_categories=[
                ServiceCategory(name=c.name, treatments=list(c.treatments))
                for c in p.service_categories
            ],
            booking_methods=list(p.booking_methods),
            website_highlights=list(p.website_highlights),
        )
