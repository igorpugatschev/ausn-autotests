"""
Operation models for API responses.
"""

from datetime import date as date_type
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel
from pydantic import Field


class OperationRecentItem(BaseModel):
    """
    Recent operation item response model.

    Corresponds to simplified operation format from /api/v1/operation/recent endpoint.
    """

    date: date_type = Field(..., description="Operation date")
    counterparty: str = Field(..., description="Counterparty name")
    amount: float = Field(..., description="Operation amount")
    paymentPurpose: str | None = Field(None, description="Payment purpose")
    docNo: str | None = Field(None, description="Document number")


class OperationDetailResponse(BaseModel):
    """
    Detailed operation response model.

    Corresponds to OperationDetailResponse DTO from backend.
    """

    operation_id: UUID = Field(..., description="Unique operation identifier")
    operation_date: date_type = Field(..., description="Operation date")
    amount: float = Field(..., description="Operation amount")
    counterparty_inn: str = Field(..., description="Counterparty INN")
    cash_flow_direction: str = Field(..., description="Cash flow direction (INCOMING/OUTGOING)")
    description: str | None = Field(None, description="Operation description")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        from_attributes = True
        populate_by_name = True


class OperationRecentResponse(BaseModel):
    """
    Recent operation list response with pagination.

    Corresponds to response from /api/v1/operation/recent endpoint.
    """

    content: list[OperationRecentItem] = Field(..., description="List of recent operations")
    currentPage: int = Field(..., description="Current page number")
    pageSize: int = Field(..., description="Page size")
    totalElements: int = Field(..., alias="totalItems", description="Total number of elements")
    totalPages: int = Field(..., description="Total number of pages")

    class Config:
        from_attributes = True
        populate_by_name = True


class OperationListResponse(BaseModel):
    """
    Operation list response with pagination.

    Corresponds to OperationListResponse DTO from backend.
    """

    content: list[OperationDetailResponse] = Field(..., description="List of operations")
    currentPage: int = Field(..., description="Current page number")
    pageSize: int = Field(..., description="Page size")
    totalElements: int = Field(..., alias="totalItems", description="Total number of elements")
    totalPages: int = Field(..., description="Total number of pages")

    class Config:
        from_attributes = True
        populate_by_name = True


class OperationProcessInfo(BaseModel):
    """
    Process information in Admin Panel operation card.

    Contract: Confluence page 191365480, GET /api/v1/admin/operations/{operationId}/processes.
    """

    updatedAt: datetime | None = Field(None, description="Process update timestamp")
    status: str = Field(..., description="Mapped process status")
    stageService: str | None = Field(None, description="Service interaction stage")


class OperationProcessesResponse(BaseModel):
    """
    Operation processes response for Admin Panel operation card.

    Contract: Confluence page 191365480.
    """

    inn: str = Field(..., description="Taxpayer INN")
    id: str = Field(..., description="Operation id")
    traceId: str | None = Field(None, description="Operation trace id")
    status: str | None = Field(None, description="Mapped operation status")
    sentProcess: OperationProcessInfo | None = Field(None, description="Sent process")
    cancelProcess: OperationProcessInfo | None = Field(None, description="Cancel process")
    isCancelPossible: bool = Field(..., description="Cancel action availability")
    isCancelRestartPossible: bool = Field(..., description="Cancel restart action availability")
    isSentRestartPossible: bool = Field(..., description="Sent restart action availability")
