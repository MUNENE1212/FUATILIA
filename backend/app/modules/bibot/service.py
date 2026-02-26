"""
BI BOT Service
Business logic for conversational BI and query processing
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from datetime import datetime
import uuid
import time

from app.modules.bibot.models import (
    Conversation,
    BIBOTMessage,
    BIQuery,
    MessageRole,
    QueryStatus
)
from app.modules.bibot.schemas import (
    ConversationCreate,
    ConversationUpdate,
    ChatRequest,
    MessageCreate,
    ConversationResponse,
    ConversationListResponse,
    ChatResponse,
    MessageResponse,
    FeedbackCreate
)
from app.modules.bibot.rag_service import RAGService
from app.modules.auth.dependencies import get_current_user


class BIBOTService:
    """
    BI BOT service for managing conversations and queries
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.rag_service = RAGService(db)

    async def create_conversation(
        self,
        data: ConversationCreate,
        user_id: int,
        tenant_id: int,
        organization_id: int
    ) -> Conversation:
        """Create a new conversation"""
        conversation = Conversation(
            user_id=user_id,
            tenant_id=tenant_id,
            organization_id=organization_id,
            title=data.title,
            context=data.context,
            conversation_id=str(uuid.uuid4()),
            started_at=datetime.utcnow(),
            last_activity_at=datetime.utcnow()
        )

        self.db.add(conversation)
        await self.db.commit()
        await self.db.refresh(conversation)

        # Add initial message if provided
        if data.initial_message:
            await self.add_message(
                conversation_id=conversation.id,
                user_id=user_id,
                tenant_id=tenant_id,
                role=MessageRole.USER,
                content=data.initial_message
            )

        return conversation

    async def get_conversation(
        self,
        conversation_id: int,
        user_id: int,
        tenant_id: int
    ) -> Optional[Conversation]:
        """Get conversation by ID with messages"""
        result = await self.db.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id,
                    Conversation.tenant_id == tenant_id
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_conversations(
        self,
        user_id: int,
        tenant_id: int,
        include_archived: bool = False,
        limit: int = 50
    ) -> List[Conversation]:
        """List user's conversations"""
        conditions = [
            Conversation.user_id == user_id,
            Conversation.tenant_id == tenant_id
        ]

        if not include_archived:
            conditions.append(Conversation.is_active == True)

        result = await self.db.execute(
            select(Conversation)
            .where(and_(*conditions))
            .order_by(Conversation.last_activity_at.desc())
            .limit(limit)
        )
        return result.scalars().all()

    async def update_conversation(
        self,
        conversation_id: int,
        data: ConversationUpdate,
        user_id: int,
        tenant_id: int
    ) -> Optional[Conversation]:
        """Update conversation details"""
        conversation = await self.get_conversation(conversation_id, user_id, tenant_id)
        if not conversation:
            return None

        # Update fields if provided
        if data.title is not None:
            conversation.title = data.title
        if data.context is not None:
            conversation.context = data.context
        if data.is_active is not None:
            conversation.is_active = data.is_active
        if data.is_pinned is not None:
            conversation.is_pinned = data.is_pinned

        conversation.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(conversation)

        return conversation

    async def delete_conversation(
        self,
        conversation_id: int,
        user_id: int,
        tenant_id: int
    ) -> bool:
        """Delete conversation (soft delete by archiving)"""
        conversation = await self.get_conversation(conversation_id, user_id, tenant_id)
        if not conversation:
            return False

        conversation.is_active = False
        conversation.updated_at = datetime.utcnow()
        await self.db.commit()

        return True

    async def add_message(
        self,
        conversation_id: int,
        user_id: int,
        tenant_id: int,
        role: str,
        content: str,
        query_type: Optional[str] = None,
        query_results: Optional[Dict[str, Any]] = None,
        chart_config: Optional[Dict[str, Any]] = None,
        confidence_score: Optional[float] = None
    ) -> BIBOTMessage:
        """Add a message to conversation"""
        message = BIBOTMessage(
            conversation_id=conversation_id,
            user_id=user_id,
            tenant_id=tenant_id,
            role=role,
            content=content,
            query_type=query_type,
            query_status=QueryStatus.COMPLETED if query_results else None,
            query_results=query_results,
            chart_config=chart_config,
            confidence_score=confidence_score
        )

        self.db.add(message)

        # Update conversation stats
        await self.db.execute(
            select(Conversation)
            .where(Conversation.id == conversation_id)
        )
        conversation = await self.get_conversation(conversation_id, user_id, tenant_id)
        if conversation:
            conversation.message_count += 1
            conversation.last_activity_at = datetime.utcnow()
            if role == MessageRole.USER and query_type:
                conversation.total_queries += 1

        await self.db.commit()
        await self.db.refresh(message)

        return message

    async def process_chat_message(
        self,
        request: ChatRequest,
        user_id: int,
        tenant_id: int,
        organization_id: int
    ) -> ChatResponse:
        """
        Process user chat message and generate response
        """
        start_time = time.time()

        # Get or create conversation
        if request.conversation_id:
            conversation = await self.get_conversation(
                request.conversation_id,
                user_id,
                tenant_id
            )
            if not conversation:
                raise ValueError("Conversation not found")
        else:
            # Create new conversation
            create_data = ConversationCreate(
                title="New Conversation",
                initial_message=request.message
            )
            conversation = await self.create_conversation(
                create_data,
                user_id,
                tenant_id,
                organization_id
            )

        # Add user message
        user_message = await self.add_message(
            conversation_id=conversation.id,
            user_id=user_id,
            tenant_id=tenant_id,
            role=MessageRole.USER,
            content=request.message
        )

        # Classify query type
        query_type = await self.rag_service.classify_query_type(request.message)

        # Generate SQL query
        sql_generation = await self.rag_service.generate_sql_query(
            natural_query=request.message,
            query_type=query_type,
            tenant_id=tenant_id,
            organization_id=organization_id,
            time_range=None,
            filters=None
        )

        # Execute query
        execution_result = await self.rag_service.execute_bi_query(
            sql_query=sql_generation["sql_query"],
            params=sql_generation["query_params"]
        )

        # Generate summary
        result_summary = await self.rag_service.generate_response_summary(
            query=request.message,
            query_type=query_type,
            results=execution_result.get("data", [])
        )

        # Suggest chart configuration
        chart_config = await self.rag_service.suggest_chart_config(
            query_type=query_type,
            results=execution_result.get("data", [])
        )

        # Generate follow-up suggestions
        suggestions = await self.rag_service.generate_followup_suggestions(
            query=request.message,
            query_type=query_type
        )

        # Build assistant response
        assistant_content = f"{result_summary}\n\n"
        if execution_result.get("success") and execution_result.get("rows_returned", 0) > 0:
            assistant_content += f"I found {execution_result['rows_returned']} results matching your query."

        # Add assistant message
        processing_time = int((time.time() - start_time) * 1000)
        assistant_message = await self.add_message(
            conversation_id=conversation.id,
            user_id=user_id,
            tenant_id=tenant_id,
            role=MessageRole.ASSISTANT,
            content=assistant_content,
            query_type=query_type,
            query_results={
                "success": execution_result.get("success"),
                "data": execution_result.get("data", []),
                "rows_returned": execution_result.get("rows_returned", 0)
            } if execution_result.get("success") else None,
            chart_config=chart_config,
            confidence_score=0.8  # Default confidence
        )

        # Save BI query for analytics
        bi_query = BIQuery(
            tenant_id=tenant_id,
            organization_id=organization_id,
            user_id=user_id,
            query_id=str(uuid.uuid4()),
            natural_language_query=request.message,
            query_type=query_type,
            generated_sql=sql_generation["sql_query"],
            sql_parameters=sql_generation["query_params"],
            tables_accessed=sql_generation["tables_accessed"],
            execution_status="completed" if execution_result.get("success") else "failed",
            execution_time_ms=processing_time,
            rows_returned=execution_result.get("rows_returned"),
            result_summary=result_summary,
            result_data=execution_result.get("data", [])[:10] if execution_result.get("success") else None,
            chart_suggestion=chart_config,
            confidence_score=0.8
        )

        self.db.add(bi_query)
        await self.db.commit()

        return ChatResponse(
            conversation_id=conversation.id,
            conversation_title=conversation.title,
            message_id=assistant_message.id,
            role=assistant_message.role,
            content=assistant_message.content,
            query_type=query_type,
            query_results=assistant_message.query_results,
            chart_config=chart_config,
            confidence_score=0.8,
            processing_time_ms=processing_time,
            suggestions=suggestions
        )

    async def submit_feedback(
        self,
        feedback: FeedbackCreate,
        user_id: int,
        tenant_id: int
    ) -> Optional[BIBOTMessage]:
        """Submit feedback for a message"""
        result = await self.db.execute(
            select(BIBOTMessage)
            .where(
                and_(
                    BIBOTMessage.id == feedback.message_id,
                    BIBOTMessage.user_id == user_id,
                    BIBOTMessage.tenant_id == tenant_id
                )
            )
        )
        message = result.scalar_one_or_none()

        if not message:
            return None

        message.is_helpful = feedback.is_helpful
        message.feedback = feedback.feedback
        message.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(message)

        return message

    async def get_conversation_history(
        self,
        conversation_id: int,
        user_id: int,
        tenant_id: int
    ) -> List[Dict[str, Any]]:
        """Get conversation history as structured messages"""
        conversation = await self.get_conversation(conversation_id, user_id, tenant_id)
        if not conversation:
            return []

        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.created_at.isoformat(),
                "query_type": msg.query_type,
                "has_results": msg.query_results is not None
            }
            for msg in conversation.messages
        ]

    async def get_analytics(
        self,
        user_id: int,
        tenant_id: int
    ) -> Dict[str, Any]:
        """Get BI BOT usage analytics"""
        # Total conversations
        total_conversations = await self.db.execute(
            select(func.count(Conversation.id))
            .where(
                and_(
                    Conversation.user_id == user_id,
                    Conversation.tenant_id == tenant_id
                )
            )
        )
        total_conv_count = total_conversations.scalar() or 0

        # Total messages
        total_messages = await self.db.execute(
            select(func.count(BIBOTMessage.id))
            .where(
                and_(
                    BIBOTMessage.user_id == user_id,
                    BIBOTMessage.tenant_id == tenant_id
                )
            )
        )
        total_msg_count = total_messages.scalar() or 0

        # Total queries executed
        total_queries = await self.db.execute(
            select(func.count(BIQuery.id))
            .where(
                and_(
                    BIQuery.user_id == user_id,
                    BIQuery.tenant_id == tenant_id
                )
            )
        )
        total_query_count = total_queries.scalar() or 0

        # Query type distribution
        query_types = await self.db.execute(
            select(BIQuery.query_type, func.count(BIQuery.id))
            .where(
                and_(
                    BIQuery.user_id == user_id,
                    BIQuery.tenant_id == tenant_id
                )
            )
            .group_by(BIQuery.query_type)
        )
        query_type_distribution = {qt: count for qt, count in query_types.all()}

        return {
            "total_conversations": total_conv_count,
            "total_messages": total_msg_count,
            "total_queries": total_query_count,
            "query_type_distribution": query_type_distribution
        }
