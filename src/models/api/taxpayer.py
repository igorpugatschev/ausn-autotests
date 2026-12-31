"""
Taxpayer models for API responses.
"""

from datetime import date

from pydantic import BaseModel
from pydantic import Field


class TaxpayerDTO(BaseModel):
    """
    Taxpayer information response model.

    Corresponds to TaxpayerDTO from backend.
    """

    inn: str = Field(..., description="Taxpayer INN")
    full_name: str = Field(..., description="Full name")
    short_name: str | None = Field(None, description="Short name")
    ogrn: str | None = Field(None, description="OGRN/OGRNIP")
    kpp: str | None = Field(None, description="KPP (for legal entities)")
    registration_date: date = Field(..., description="Registration date")
    tax_regime: str | None = Field(None, description="Tax regime")
    status: str = Field(..., description="Taxpayer status")

    class Config:
        from_attributes = True
        populate_by_name = True
