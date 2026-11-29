"""GET /clinic: landing-page profile parsed from clinic_knowledge.md."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import AppContainer, get_container
from app.schemas.clinic import ClinicProfile

router = APIRouter(tags=["clinic"])


@router.get("/clinic", response_model=ClinicProfile)
async def clinic_profile(c: AppContainer = Depends(get_container)) -> ClinicProfile:
    return ClinicProfile.from_record(c.knowledge.profile)
