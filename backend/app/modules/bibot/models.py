"""
BI BOT Models
Conversational Business Intelligence with RAG and Multi-tenancy
"""

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer, JSON, Float
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
import uuid

from app.shared.base_model import BaseModel
from app.shared.database import Base


class MessageRole(str, enum.Enum):
    """Message roles in conversation"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class QueryType(str, enum.Enum):
    """Types of BI queries"""
    SALES_ANALYTICS = "sales_analytics"
    EXPENSE_ANALYTICS = "expense_analytics"
    CASH_FLOW = "cash_flow"
    INVENTORY = "inventory"
    CUSTOMER_INSIGHTS = "customer_insights"
    PERFORMANCE = "performance"
    FORECASTING = "forecasting"
    GENERAL = "general"


class QueryStatus(str, enum.Enum):
    """Query execution status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Conversation(Base, BaseModel):
    """
    BI BOT conversation model
    Stores chat conversations with multi-tenant support
    """

    __tablename__ = "bibot_conversations"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Conversation Details
    title = Column(String(255), nullable=False, default="New Conversation")
    conversation_id = Column(String(100), unique=True, nullable=False, index=True)  # UUID for external reference

    # Context and Preferences
    context = Column(Text, nullable=True)  # Conversation context/purpose
    preferences = Column(JSON, nullable=True)  # User preferences (default charts, time ranges, etc.)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)  # Active vs archived conversations
    is_pinned = Column(Boolean, default=False, nullable=False)  # Pinned conversations

    # Statistics
    message_count = Column(Integer, default=0, nullable=False)
    total_queries = Column(Integer, default=0, nullable=False)

    # Metadata
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_activity_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    messages = relationship("BIBOTMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="BIBOTMessage.created_at")

    def __repr__(self):
        return f"<Conversation(id={self.id}, title='{self.title}', user_id={self.user_id})>"


class BIBOTMessage(Base, BaseModel):
    """
    BI BOT message model
    Stores individual messages in conversations
    """

    __tablename__ = "bibot_messages"

    # Foreign Keys
    conversation_id = Column(Integer, ForeignKey("bibot_conversations.id"), nullable=False, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Message Details
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)

    # BI Query Metadata (if message triggers a query)
    query_type = Column(String(50), nullable=True)  # sales_analytics, cash_flow, etc.
    query_status = Column(String(20), nullable=True)  # pending, completed, failed

    # Query Results (if assistant message with data)
    query_results = Column(JSON, nullable=True)  # Store query results
    chart_config = Column(JSON, nullable=True)  # Chart configuration (type, axes, etc.)
    sql_query = Column(Text, nullable=True)  # Generated SQL query
    sql_params = Column(JSON, nullable=True)  # SQL parameters

    # RAG Metadata (semantic search)
    retrieved_contexts = Column(JSON, nullable=True)  # Retrieved similar queries/documents
    confidence_score = Column(Float, nullable=True)  # Confidence in the answer

    # Performance Metrics
    processing_time_ms = Column(Integer, nullable=True)  # Time to generate response
    tokens_used = Column(Integer, nullable=True)  # LLM tokens used

    # User Feedback
    is_helpful = Column(Boolean, nullable=True)  # User thumbs up/down
    feedback = Column(Text, nullable=True)  # User feedback text

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    user = relationship("User", foreign_keys=[user_id])

    def __repr__(self):
        return f"<BIBOTMessage(id={self.id}, role={self.role}, conversation_id={self.conversation_id})>"


class BIQuery(Base, BaseModel):
    """
    Business Intelligence query model
    Stores executed queries for analytics and learning
    """

    __tablename__ = "bi_queries"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Query Details
    query_id = Column(String(100), unique=True, nullable=False, index=True)  # UUID for reference
    natural_language_query = Column(Text, nullable=False)  # User's natural language question
    query_type = Column(String(50), nullable=False)  # sales_analytics, expense_analysis, etc.

    # SQL Generation
    generated_sql = Column(Text, nullable=False)  # Generated SQL query
    sql_parameters = Column(JSON, nullable=True)  # Query parameters
    tables_accessed = Column(JSON, nullable=True)  # List of tables accessed

    # Execution Results
    execution_status = Column(String(20), nullable=False)  # completed, failed, partial
    execution_time_ms = Column(Integer, nullable=True)
    rows_returned = Column(Integer, nullable=True)

    # Results Summary
    result_summary = Column(Text, nullable=True)  # Natural language summary
    result_data = Column(JSON, nullable=True)  # Actual result data (sample)
    chart_suggestion = Column(JSON, nullable=True)  # Suggested visualization

    # Feedback and Learning
    user_rating = Column(Integer, nullable=True)  # 1-5 stars
    user_feedback = Column(Text, nullable=True)
    is_bookmarked = Column(Boolean, default=False, nullable=False)

    # AI Metadata
    model_used = Column(String(100), nullable=True)  # LLM model used
    confidence_score = Column(Float, nullable=True)
    tokens_used = Column(Integer, nullable=True)

    # Relationships
    user = relationship("User", foreign_keys=[user_id])

    def __repr__(self):
        return f"<BIQuery(id={self.id}, query_type={self.query_type}, status={self.execution_status})>"


class BIBOTKnowledge(Base, BaseModel):
    """
    BI BOT knowledge base
    Stores business knowledge, insights, and documentation for RAG
    """

    __tablename__ = "bibot_knowledge"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)

    # Knowledge Entry
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)

    # Categorization
    category = Column(String(100), nullable=True, index=True)  # sales, inventory, financial, etc.
    tags = Column(JSON, nullable=True)  # Array of tags

    # Type and Source
    knowledge_type = Column(String(50), nullable=False)  # documentation, faq, insight, pattern
    source = Column(String(255), nullable=True)  # Where this knowledge came from

    # Vector Embedding (for semantic search)
    embedding = Column(JSON, nullable=True)  # Vector embedding as JSON array
    embedding_model = Column(String(100), nullable=True)  # Model used for embedding

    # Usage Statistics
    access_count = Column(Integer, default=0, nullable=False)
    last_accessed_at = Column(DateTime, nullable=True)
    helpful_count = Column(Integer, default=0, nullable=False)
    not_helpful_count = Column(Integer, default=0, nullable=False)

    # Status
    is_published = Column(Boolean, default=True, nullable=False)
    is_featured = Column(Boolean, default=False, nullable=False)

    def __repr__(self):
        return f"<BIBOTKnowledge(id={self.id}, title='{self.title}', category={self.category})>"
