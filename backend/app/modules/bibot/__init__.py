"""
BI BOT Module
Business Intelligence Conversational AI with RAG
"""

from app.modules.bibot.models import (
    Conversation,
    BIBOTMessage,
    BIQuery,
    BIBOTKnowledge,
    MessageRole,
    QueryType,
    QueryStatus
)

from app.modules.bibot.service import BIBOTService
from app.modules.bibot.rag_service import RAGService

__all__ = [
    "Conversation",
    "BIBOTMessage",
    "BIQuery",
    "BIBOTKnowledge",
    "MessageRole",
    "QueryType",
    "QueryStatus",
    "BIBOTService",
    "RAGService"
]
