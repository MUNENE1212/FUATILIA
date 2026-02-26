"""
BI BOT Router
API endpoints for conversational Business Intelligence
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.shared.database import get_db
from app.modules.bibot.service import BIBOTService
from app.modules.bibot.rag_service import RAGService
from app.modules.bibot.schemas import (
    ConversationCreate,
    ConversationUpdate,
    ConversationResponse,
    ConversationListResponse,
    ChatRequest,
    ChatResponse,
    FeedbackCreate,
    FeedbackResponse,
    SearchResponse,
    SearchResult,
    AnalyticsQuery,
    AnalyticsResponse
)
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User

router = APIRouter()


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new BI BOT conversation

    - **title**: Conversation title (default: "New Conversation")
    - **context**: Optional context/purpose for the conversation
    - **initial_message**: First message to send
    """
    service = BIBOTService(db)

    # Get user's organization from token or context
    # For now, using default organization_id = 1 (should be from token)
    organization_id = 1  # TODO: Get from token/context

    conversation = await service.create_conversation(
        data=data,
        user_id=current_user.id,
        tenant_id=current_user.tenant_id,
        organization_id=organization_id
    )

    # Load messages for response
    conversation_with_messages = await service.get_conversation(
        conversation.id,
        current_user.id,
        current_user.tenant_id
    )

    return conversation_with_messages


@router.get("/conversations", response_model=List[ConversationListResponse])
async def list_conversations(
    include_archived: bool = False,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List user's conversations

    - **include_archived**: Include archived conversations
    - **limit**: Maximum number of conversations to return
    """
    service = BIBOTService(db)
    conversations = await service.list_conversations(
        user_id=current_user.id,
        tenant_id=current_user.tenant_id,
        include_archived=include_archived,
        limit=limit
    )

    return conversations


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get conversation details with all messages
    """
    service = BIBOTService(db)
    conversation = await service.get_conversation(
        conversation_id,
        current_user.id,
        current_user.tenant_id
    )

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    return conversation


@router.put("/conversations/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: int,
    data: ConversationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update conversation details

    - **title**: New conversation title
    - **context**: Updated context
    - **is_active**: Archive/unarchive conversation
    - **is_pinned**: Pin/unpin conversation
    """
    service = BIBOTService(db)
    conversation = await service.update_conversation(
        conversation_id=conversation_id,
        data=data,
        user_id=current_user.id,
        tenant_id=current_user.tenant_id
    )

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    return conversation


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete conversation (soft delete/archives the conversation)
    """
    service = BIBOTService(db)
    success = await service.delete_conversation(
        conversation_id=conversation_id,
        user_id=current_user.id,
        tenant_id=current_user.tenant_id
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    return None


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Send a chat message and get AI-powered response

    - **message**: User's message/question
    - **conversation_id**: Optional conversation ID (creates new if not provided)
    - **preferences**: Optional response preferences

    Returns assistant's response with:
    - Query results
    - Chart configurations
    - Follow-up suggestions
    """
    service = BIBOTService(db)

    # Get user's organization
    organization_id = 1  # TODO: Get from token/context

    try:
        response = await service.process_chat_message(
            request=request,
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            organization_id=organization_id
        )
        return response
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing message: {str(e)}"
        )


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    feedback: FeedbackCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Submit feedback for a bot response

    - **message_id**: ID of the message to provide feedback on
    - **is_helpful**: Whether the response was helpful (thumbs up/down)
    - **feedback**: Optional detailed feedback text
    """
    service = BIBOTService(db)
    message = await service.submit_feedback(
        feedback=feedback,
        user_id=current_user.id,
        tenant_id=current_user.tenant_id
    )

    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )

    return FeedbackResponse(
        id=message.id,
        message_id=message.id,
        is_helpful=message.is_helpful,
        feedback=message.feedback,
        created_at=message.updated_at
    )


@router.get("/search", response_model=SearchResponse)
async def search_knowledge(
    query: str,
    category: str = None,
    limit: int = 5,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Search the BI knowledge base

    - **query**: Search query
    - **category**: Optional category filter (sales, expenses, cash_flow, etc.)
    - **limit**: Maximum number of results
    """
    rag_service = RAGService(db)
    results = await rag_service.search_knowledge_base(
        query=query,
        tenant_id=current_user.tenant_id,
        category=category,
        limit=limit
    )

    return SearchResponse(
        query=query,
        results=[SearchResult(**r.dict()) for r in results],
        total_results=len(results)
    )


@router.get("/conversations/{conversation_id}/history")
async def get_conversation_history(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get conversation history as structured messages
    """
    service = BIBOTService(db)
    history = await service.get_conversation_history(
        conversation_id=conversation_id,
        user_id=current_user.id,
        tenant_id=current_user.tenant_id
    )

    return {
        "conversation_id": conversation_id,
        "messages": history
    }


@router.get("/analytics")
async def get_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get BI BOT usage analytics for the current user

    Returns:
    - Total conversations
    - Total messages
    - Total queries executed
    - Query type distribution
    """
    service = BIBOTService(db)
    analytics = await service.get_analytics(
        user_id=current_user.id,
        tenant_id=current_user.tenant_id
    )

    return analytics


@router.post("/query", response_model=ChatResponse)
async def execute_bi_query(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Execute a BI query (alias for /chat endpoint)

    This endpoint provides the same functionality as /chat but with a clearer
    name for programmatic access.
    """
    return await chat(request, db, current_user)


@router.get("/suggestions")
async def get_suggestions(
    query_type: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get suggested follow-up questions based on query type

    - **query_type**: Type of query (sales_analytics, expense_analytics, etc.)
    """
    rag_service = RAGService(db)

    # Example queries for different types
    suggestions_by_type = {
        "sales_analytics": [
            "What are my top-selling products?",
            "Show me sales trends this month",
            "Who are my best customers?",
            "Compare this month to last month"
        ],
        "expense_analytics": [
            "What are my largest expenses?",
            "Show expense trends over time",
            "Break down expenses by category",
            "Compare expenses to budget"
        ],
        "cash_flow": [
            "What's my current cash position?",
            "Show recent transactions",
            "Cash flow trends this month",
            "Which accounts have the highest balance?"
        ],
        "inventory": [
            "What products are low in stock?",
            "Show inventory value",
            "Top-selling items this week",
            "Which products need restocking?"
        ]
    }

    suggestions = suggestions_by_type.get(query_type, [
        "Show me sales analytics",
        "What are my expenses?",
        "Check cash flow",
        "Inventory status"
    ])

    return {
        "query_type": query_type,
        "suggestions": suggestions
    }
