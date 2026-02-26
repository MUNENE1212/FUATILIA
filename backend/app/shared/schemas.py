"""
Common Response Schemas
Standardized response formats for API endpoints
"""

from typing import Generic, TypeVar, Optional, Any, List
from pydantic import BaseModel, Field
from datetime import datetime

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standard API response wrapper"""
    success: bool = Field(description="Indicates if the request was successful")
    message: str = Field(description="Human-readable message")
    data: Optional[T] = Field(default=None, description="Response data")
    error: Optional["ErrorDetail"] = Field(default=None, description="Error details if failed")

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Request successful",
                "data": {},
                "error": None
            }
        }


class ErrorDetail(BaseModel):
    """Error detail structure"""
    code: int = Field(description="HTTP status code or error code")
    type: str = Field(description="Error type (e.g., 'validation_error', 'not_found')")
    details: Optional[Any] = Field(default=None, description="Additional error details")


class PaginationParams(BaseModel):
    """Pagination parameters for list endpoints"""
    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")

    @property
    def offset(self) -> int:
        """Calculate offset for database query"""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Get limit for database query"""
        return self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response wrapper"""
    success: bool = True
    message: str = "Data retrieved successfully"
    data: List[T] = Field(default_factory=list, description="List of items")
    pagination: "PaginationMeta" = Field(description="Pagination metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Data retrieved successfully",
                "data": [],
                "pagination": {
                    "page": 1,
                    "page_size": 20,
                    "total_items": 100,
                    "total_pages": 5,
                    "has_next": True,
                    "has_previous": False
                }
            }
        }


class PaginationMeta(BaseModel):
    """Pagination metadata"""
    page: int = Field(description="Current page number")
    page_size: int = Field(description="Items per page")
    total_items: int = Field(description="Total number of items")
    total_pages: int = Field(description="Total number of pages")
    has_next: bool = Field(description="Whether there is a next page")
    has_previous: bool = Field(description="Whether there is a previous page")


class TimestampsMixin(BaseModel):
    """Mixin for created_at and updated_at timestamps"""
    created_at: datetime = Field(description="Timestamp when the record was created")
    updated_at: datetime = Field(description="Timestamp when the record was last updated")


class IdResponse(BaseModel):
    """Response with ID of created/updated resource"""
    id: int = Field(description="ID of the resource")
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(default=None, description="Update timestamp")


# Update forward references
ApiResponse.model_rebuild()
PaginatedResponse.model_rebuild()
