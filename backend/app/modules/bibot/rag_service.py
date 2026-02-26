"""
RAG Service for BI BOT
Retrieval Augmented Generation with semantic search and query generation
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, text
from sqlalchemy.orm import selectinload
import json
import re
from datetime import datetime, timedelta

from app.modules.bibot.models import (
    BIBOTKnowledge,
    BIBOTMessage,
    BIQuery,
    Conversation,
    QueryType,
    QueryStatus
)
from app.modules.bibot.schemas import (
    SearchResult,
    ChatResponse,
    MessageResponse
)


class RAGService:
    """
    Retrieval Augmented Generation service
    Handles semantic search, knowledge retrieval, and query generation
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_knowledge_base(
        self,
        query: str,
        tenant_id: int,
        category: Optional[str] = None,
        limit: int = 5
    ) -> List[SearchResult]:
        """
        Search knowledge base using semantic similarity
        For now, uses keyword matching. Can be upgraded to vector embeddings
        """
        # Build query conditions
        conditions = [
            BIBOTKnowledge.tenant_id == tenant_id,
            BIBOTKnowledge.is_published == True
        ]

        if category:
            conditions.append(BIBOTKnowledge.category == category)

        # Search in title and content (keyword-based for now)
        search_terms = query.lower().split()
        or_conditions = []

        for term in search_terms:
            or_conditions.append(
                or_(
                    BIBOTKnowledge.title.ilike(f"%{term}%"),
                    BIBOTKnowledge.content.ilike(f"%{term}%")
                )
            )

        if or_conditions:
            # Combine with OR for search terms
            query_filter = and_(*conditions, or_(*or_conditions))
        else:
            query_filter = and_(*conditions)

        result = await self.db.execute(
            select(BIBOTKnowledge)
            .where(query_filter)
            .order_by(BIBOTKnowledge.access_count.desc())
            .limit(limit)
        )
        knowledge_entries = result.scalars().all()

        # Convert to search results with simple similarity scoring
        search_results = []
        query_lower = query.lower()

        for entry in knowledge_entries:
            # Calculate simple similarity score based on keyword overlap
            score = self._calculate_similarity(query_lower, entry.title.lower(), entry.content.lower())

            search_results.append(SearchResult(
                knowledge_id=entry.id,
                title=entry.title,
                content=entry.content[:500] + "..." if len(entry.content) > 500 else entry.content,
                category=entry.category,
                similarity_score=score
            ))

            # Update access count
            entry.access_count += 1
            entry.last_accessed_at = datetime.utcnow()

        await self.db.commit()

        # Sort by similarity score
        search_results.sort(key=lambda x: x.similarity_score, reverse=True)
        return search_results

    def _calculate_similarity(self, query: str, title: str, content: str) -> float:
        """Calculate simple similarity score between query and text"""
        query_words = set(query.split())
        title_words = set(title.split())
        content_words = set(content.split())

        # Title matches are worth more
        title_score = len(query_words & title_words) / max(len(query_words), 1) * 0.5
        content_score = len(query_words & content_words) / max(len(query_words), 1) * 0.3

        return min(title_score + content_score, 1.0)

    async def retrieve_relevant_context(
        self,
        query: str,
        tenant_id: int,
        query_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Retrieve relevant context from knowledge base and similar queries
        """
        # Search knowledge base
        category = query_type if query_type else None
        knowledge_results = await self.search_knowledge_base(
            query=query,
            tenant_id=tenant_id,
            category=category,
            limit=3
        )

        # Find similar past queries
        similar_queries = await self._find_similar_queries(query, tenant_id, limit=3)

        return {
            "knowledge_entries": [k.dict() for k in knowledge_results],
            "similar_queries": similar_queries,
            "query_type": query_type
        }

    async def _find_similar_queries(
        self,
        query: str,
        tenant_id: int,
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Find similar past queries"""
        result = await self.db.execute(
            select(BIQuery)
            .where(
                and_(
                    BIQuery.tenant_id == tenant_id,
                    BIQuery.execution_status == "completed",
                    BIQuery.natural_language_query.ilike(f"%{query[:50]}%")
                )
            )
            .order_by(BIQuery.created_at.desc())
            .limit(limit)
        )
        queries = result.scalars().all()

        return [
            {
                "query_id": q.query_id,
                "natural_language_query": q.natural_language_query,
                "query_type": q.query_type,
                "result_summary": q.result_summary
            }
            for q in queries
        ]

    async def classify_query_type(self, query: str) -> str:
        """
        Classify the type of BI query based on natural language
        """
        query_lower = query.lower()

        # Define keyword patterns for each query type
        query_patterns = {
            QueryType.SALES_ANALYTICS: [
                'sales', 'revenue', 'sold', 'selling', 'transactions', 'checkout',
                'sales data', 'sales figures', 'total sales', 'sales report'
            ],
            QueryType.EXPENSE_ANALYTICS: [
                'expense', 'spending', 'cost', 'expenses', 'paid', 'payment',
                'operating cost', 'overhead', 'expenditure', 'budget'
            ],
            QueryType.CASH_FLOW: [
                'cash', 'balance', 'bank', 'money', 'flow', 'liquidity',
                'cash on hand', 'bank balance', 'cash position', 'available cash'
            ],
            QueryType.INVENTORY: [
                'inventory', 'stock', 'product', 'items', 'goods', 'warehouse',
                'stock level', 'product count', 'inventory value', 'in stock'
            ],
            QueryType.CUSTOMER_INSIGHTS: [
                'customer', 'client', 'buyer', 'purchaser', 'consumer',
                'customer behavior', 'customer data', 'client information'
            ],
            QueryType.PERFORMANCE: [
                'performance', 'kpi', 'metric', 'growth', 'profit', 'margin',
                'business performance', 'key metrics', 'growth rate', 'profit margin'
            ],
            QueryType.FORECASTING: [
                'forecast', 'predict', 'trend', 'projection', 'future',
                'predictive', 'forecasting', 'trend analysis', 'projected'
            ]
        }

        # Score each query type
        type_scores = {}
        for qtype, patterns in query_patterns.items():
            score = sum(1 for pattern in patterns if pattern in query_lower)
            if score > 0:
                type_scores[qtype] = score

        # Return the highest scoring type, or GENERAL if no matches
        if type_scores:
            return max(type_scores, key=type_scores.get)
        return QueryType.GENERAL

    async def generate_sql_query(
        self,
        natural_query: str,
        query_type: str,
        tenant_id: int,
        organization_id: int,
        time_range: Optional[Dict[str, str]] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate SQL query from natural language
        For now, uses template-based approach. Can be upgraded to LLM-based
        """
        # This is a simplified version - production should use LLM
        sql_query = ""
        query_params = {}
        tables_accessed = []

        if query_type == QueryType.SALES_ANALYTICS:
            sql_query = """
                SELECT
                    DATE(s.created_at) as date,
                    COUNT(*) as total_sales,
                    SUM(s.total_amount) as revenue,
                    AVG(s.total_amount) as avg_sale
                FROM sales s
                WHERE s.tenant_id = :tenant_id
                    AND s.organization_id = :organization_id
                    AND s.created_at BETWEEN :start_date AND :end_date
                GROUP BY DATE(s.created_at)
                ORDER BY date DESC
                LIMIT 100
            """
            tables_accessed = ["sales"]
            query_params = {
                "tenant_id": tenant_id,
                "organization_id": organization_id,
                "start_date": time_range.get("start_date") if time_range else (datetime.now() - timedelta(days=30)).isoformat(),
                "end_date": time_range.get("end_date") if time_range else datetime.now().isoformat()
            }

        elif query_type == QueryType.EXPENSE_ANALYTICS:
            sql_query = """
                SELECT
                    category,
                    COUNT(*) as total_expenses,
                    SUM(amount) as total_amount,
                    AVG(amount) as avg_expense
                FROM expenses
                WHERE tenant_id = :tenant_id
                    AND organization_id = :organization_id
                    AND created_at BETWEEN :start_date AND :end_date
                GROUP BY category
                ORDER BY total_amount DESC
            """
            tables_accessed = ["expenses"]
            query_params = {
                "tenant_id": tenant_id,
                "organization_id": organization_id,
                "start_date": time_range.get("start_date") if time_range else (datetime.now() - timedelta(days=30)).isoformat(),
                "end_date": time_range.get("end_date") if time_range else datetime.now().isoformat()
            }

        elif query_type == QueryType.CASH_FLOW:
            sql_query = """
                SELECT
                    ca.name as account_name,
                    ca.account_type,
                    ca.current_balance,
                    COUNT(ct.id) as transaction_count,
                    SUM(CASE WHEN ct.transaction_type = 'DEPOSIT' THEN ct.amount ELSE 0 END) as total_deposits,
                    SUM(CASE WHEN ct.transaction_type = 'WITHDRAWAL' THEN ct.amount ELSE 0 END) as total_withdrawals
                FROM cash_accounts ca
                LEFT JOIN cash_transactions ct ON ca.id = ct.account_id
                WHERE ca.tenant_id = :tenant_id
                    AND ca.is_active = true
                GROUP BY ca.id, ca.name, ca.account_type, ca.current_balance
                ORDER BY ca.current_balance DESC
            """
            tables_accessed = ["cash_accounts", "cash_transactions"]
            query_params = {
                "tenant_id": tenant_id
            }

        else:
            # Default: generic query
            sql_query = "SELECT 1 as placeholder"
            tables_accessed = []
            query_params = {}

        return {
            "sql_query": sql_query.strip(),
            "query_params": query_params,
            "tables_accessed": tables_accessed
        }

    async def execute_bi_query(
        self,
        sql_query: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute BI query and return results
        """
        try:
            result = await self.db.execute(text(sql_query), params)
            rows = result.fetchall()
            columns = result.keys()

            # Convert to list of dicts
            data = [dict(zip(columns, row)) for row in rows]

            return {
                "success": True,
                "data": data,
                "rows_returned": len(data)
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": [],
                "rows_returned": 0
            }

    async def generate_response_summary(
        self,
        query: str,
        query_type: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """
        Generate natural language summary of query results
        For now, uses template-based approach. Can be upgraded to LLM
        """
        if not results:
            return f"No data found for your query about {query_type.replace('_', ' ')}."

        if query_type == QueryType.SALES_ANALYTICS:
            total_revenue = sum(r.get('revenue', 0) or 0 for r in results)
            total_sales = sum(r.get('total_sales', 0) or 0 for r in results)
            return f"Found {total_sales} sales totaling {total_revenue:,.2f} KES in the selected period."

        elif query_type == QueryType.EXPENSE_ANALYTICS:
            total_expenses = sum(r.get('total_amount', 0) or 0 for r in results)
            category = results[0].get('category', 'various')
            return f"Total expenses of {total_expenses:,.2f} KES across {len(results)} categories."

        elif query_type == QueryType.CASH_FLOW:
            total_balance = sum(r.get('current_balance', 0) or 0 for r in results)
            account_count = len(results)
            return f"Current cash position: {total_balance:,.2f} KES across {account_count} accounts."

        else:
            return f"Found {len(results)} records for your query."

    async def suggest_chart_config(
        self,
        query_type: str,
        results: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        Suggest chart configuration based on query type and results
        """
        if not results:
            return None

        if query_type == QueryType.SALES_ANALYTICS:
            return {
                "type": "line",
                "title": "Sales Trend",
                "x_axis": "date",
                "y_axis": "revenue",
                "series": [
                    {"key": "revenue", "label": "Revenue (KES)", "color": "#10b981"},
                    {"key": "total_sales", "label": "Number of Sales", "color": "#3b82f6"}
                ]
            }

        elif query_type == QueryType.EXPENSE_ANALYTICS:
            return {
                "type": "bar",
                "title": "Expenses by Category",
                "x_axis": "category",
                "y_axis": "total_amount",
                "series": [
                    {"key": "total_amount", "label": "Amount (KES)", "color": "#ef4444"}
                ]
            }

        elif query_type == QueryType.CASH_FLOW:
            return {
                "type": "pie",
                "title": "Cash Distribution",
                "label_key": "account_name",
                "value_key": "current_balance"
            }

        return None

    async def generate_followup_suggestions(
        self,
        query: str,
        query_type: str
    ) -> List[str]:
        """
        Generate suggested follow-up questions
        """
        suggestions = []

        if query_type == QueryType.SALES_ANALYTICS:
            suggestions = [
                "What are my top-selling products?",
                "Show me sales by payment method",
                "Compare this month to last month",
                "Who are my best customers?"
            ]
        elif query_type == QueryType.EXPENSE_ANALYTICS:
            suggestions = [
                "Break down expenses by vendor",
                "Show expense trends over time",
                "What are my largest expense categories?",
                "Compare expenses to budget"
            ]
        elif query_type == QueryType.CASH_FLOW:
            suggestions = [
                "Show recent transactions",
                "Which accounts have the highest balance?",
                "Cash flow trends this month",
                "Forecast cash position for next month"
            ]
        else:
            suggestions = [
                "Show me more details",
                "Export this data",
                "Create a report",
                "Set up an alert"
            ]

        return suggestions[:4]  # Return top 4 suggestions
