"""
BI BOT Schemas
Pydantic schemas for request/response validation
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Any, Dict
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    """Message roles in conversation"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class QueryType(str, Enum):
    """Types of BI queries"""
    SALES_ANALYTICS = "sales_analytics"
    EXPENSE_ANALYTICS = "expense_analytics"
    CASH_FLOW = "cash_flow"
    INVENTORY = "inventory"
    CUSTOMER_INSIGHTS = "customer_insights"
    PERFORMANCE = "performance"
    FORECASTING = "forecasting"
    GENERAL = "general"


class MessageCreate(BaseModel):
    """Schema for creating a new message"""
    content: str = Field(..., min_length=1, max_length=10000, description="Message content")
    conversation_id: Optional[int] = None  # None for new conversations


class MessageResponse(BaseModel):
    """Schema for message response"""
    id: int
    conversation_id: int
    role: str
    content: str
    query_type: Optional[str] = None
    query_status: Optional[str] = None
    query_results: Optional[Dict[str, Any]] = None
    chart_config: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None
    processing_time_ms: Optional[int] = None
    is_helpful: Optional[bool] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    """Schema for creating a new conversation"""
    title: Optional[str] = "New Conversation"
    context: Optional[str] = None
    initial_message: str = Field(..., min_length=1, max_length=10000)


class ConversationUpdate(BaseModel):
    """Schema for updating conversation"""
    title: Optional[str] = None
    context: Optional[str] = None
    is_active: Optional[bool] = None
    is_pinned: Optional[bool] = None


class ConversationResponse(BaseModel):
    """Schema for conversation response"""
    id: int
    title: str
    conversation_id: str
    context: Optional[str] = None
    is_active: bool
    is_pinned: bool
    message_count: int
    total_queries: int
    started_at: datetime
    last_activity_at: datetime
    messages: List[MessageResponse] = []

    model_config = ConfigDict(from_attributes=True)


class ConversationListResponse(BaseModel):
    """Schema for conversation list (without messages)"""
    id: int
    title: str
    conversation_id: str
    message_count: int
    total_queries: int
    is_active: bool
    is_pinned: bool
    last_activity_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatRequest(BaseModel):
    """Schema for chat request"""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[int] = None
    preferences: Optional[Dict[str, Any]] = None  # User preferences for response format


class ChatResponse(BaseModel):
    """Schema for chat response"""
    conversation_id: int
    conversation_title: str
    message_id: int
    role: str
    content: str
    query_type: Optional[str] = None
    query_results: Optional[Dict[str, Any]] = None
    chart_config: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None
    processing_time_ms: Optional[int] = None
    suggestions: Optional[List[str]] = None  # Suggested follow-up questions


class BIQueryRequest(BaseModel):
    """Schema for BI query request"""
    natural_language_query: str = Field(..., min_length=1, max_length=1000)
    query_type: QueryType
    time_range: Optional[Dict[str, str]] = None  # {start_date, end_date}
    filters: Optional[Dict[str, Any]] = None  # Additional filters
    limit: Optional[int] = Field(100, ge=1, le=1000)


class BIQueryResponse(BaseModel):
    """Schema for BI query response"""
    query_id: str
    natural_language_query: str
    query_type: str
    generated_sql: Optional[str] = None
    execution_status: str
    execution_time_ms: Optional[int] = None
    rows_returned: Optional[int] = None
    result_summary: Optional[str] = None
    result_data: Optional[List[Dict[str, Any]]] = None
    chart_suggestion: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None


class FeedbackCreate(BaseModel):
    """Schema for submitting feedback"""
    message_id: int
    is_helpful: bool
    feedback: Optional[str] = Field(None, max_length=1000)


class FeedbackResponse(BaseModel):
    """Schema for feedback response"""
    id: int
    message_id: int
    is_helpful: bool
    feedback: Optional[str] = None
    created_at: datetime


class KnowledgeCreate(BaseModel):
    """Schema for creating knowledge entry"""
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1, max_length=10000)
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    knowledge_type: str = "documentation"
    source: Optional[str] = None
    is_published: bool = True
    is_featured: bool = False


class KnowledgeUpdate(BaseModel):
    """Schema for updating knowledge entry"""
    title: Optional[str] = None
    content: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    is_published: Optional[bool] = None
    is_featured: Optional[bool] = None


class KnowledgeResponse(BaseModel):
    """Schema for knowledge response"""
    id: int
    title: str
    content: str
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    knowledge_type: str
    source: Optional[str] = None
    access_count: int
    helpful_count: int
    not_helpful_count: int
    is_published: bool
    is_featured: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SearchResult(BaseModel):
    """Schema for semantic search result"""
    knowledge_id: int
    title: str
    content: str
    category: Optional[str] = None
    similarity_score: float


class SearchResponse(BaseModel):
    """Schema for search response"""
    query: str
    results: List[SearchResult]
    total_results: int


class AnalyticsQuery(BaseModel):
    """Schema for analytics query"""
    metric: str  # revenue, profit, sales_count, etc.
    time_range: Dict[str, str]  # {start_date, end_date}
    granularity: Optional[str] = "day"  # day, week, month, quarter, year
    group_by: Optional[List[str]] = None  # category, region, etc.
    filters: Optional[Dict[str, Any]] = None


class AnalyticsResponse(BaseModel):
    """Schema for analytics response"""
    metric: str
    time_range: Dict[str, str]
    data: List[Dict[str, Any]]
    summary: Optional[Dict[str, Any]] = None
    chart_config: Optional[Dict[str, Any]] = None
