"""
LLM Service for BI BOT
Integrates with OpenAI for intelligent SQL generation and response creation
"""

from typing import List, Dict, Any, Optional
from openai import AsyncOpenAI
import json

from app.shared.config import settings


class LLMService:
    """
    LLM service for AI-powered query generation and response creation
    """

    def __init__(self):
        self.client = None
        if settings.openai_api_key:
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def generate_sql_from_natural_language(
        self,
        natural_query: str,
        query_type: str,
        schema_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate SQL query from natural language using LLM
        """
        if not self.client:
            # Fallback to simple pattern matching if no API key
            return await self._generate_sql_fallback(natural_query, query_type)

        schema_info = self._format_schema_context(schema_context)

        prompt = f"""You are a SQL expert. Convert this natural language question to a PostgreSQL query.

Question: {natural_query}
Query Type: {query_type}

Database Schema:
{schema_info}

IMPORTANT RULES:
1. Return ONLY the SQL query, no explanation
2. Use proper tenant_id filtering (WHERE tenant_id = :tenant_id)
3. Use proper date filtering based on created_at or expense_date
4. Use proper aggregation (SUM, COUNT, AVG, etc.)
5. Limit results to 100 rows max
6. Use proper JOIN syntax when needed
7. Return clean SQL without markdown formatting

SQL Query:"""

        try:
            response = await self.client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a SQL expert. Generate clean PostgreSQL queries."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=settings.llm_temperature,
                max_tokens=1000
            )

            sql_query = response.choices[0].message.content.strip()

            # Clean up markdown formatting if present
            if sql_query.startswith("```sql"):
                sql_query = sql_query.replace("```sql", "").replace("```", "").strip()
            elif sql_query.startswith("```"):
                sql_query = sql_query.replace("```", "").strip()

            return {
                "sql_query": sql_query,
                "query_params": self._extract_query_params(sql_query),
                "tables_accessed": self._extract_tables(sql_query)
            }

        except Exception as e:
            print(f"LLM error: {e}")
            return await self._generate_sql_fallback(natural_query, query_type)

    async def generate_response_summary(
        self,
        query: str,
        query_type: str,
        results: List[Dict[str, Any]],
        sql_query: Optional[str] = None
    ) -> str:
        """
        Generate natural language summary of query results
        """
        if not self.client or not results:
            return self._generate_summary_fallback(query, query_type, results)

        results_preview = json.dumps(results[:5], indent=2, default=str)

        prompt = f"""Summarize these database query results in a clear, business-friendly way.

User Question: {query}
Query Type: {query_type}

Results (first 5 rows):
{results_preview}

Total rows: {len(results)}

Provide a concise summary (2-3 sentences) explaining what the data shows.
Be specific with numbers and percentages when relevant.
Focus on business insights, not technical details."""

        try:
            response = await self.client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a business intelligence analyst. Explain data insights clearly."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=500
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            print(f"LLM summary error: {e}")
            return self._generate_summary_fallback(query, query_type, results)

    async def suggest_followup_questions(
        self,
        query: str,
        query_type: str,
        results: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Generate relevant follow-up questions based on query and results
        """
        if not self.client:
            return self._get_default_suggestions(query_type)

        prompt = f"""Based on this business intelligence query, suggest 4 relevant follow-up questions.

User asked: {query}
Query type: {query_type}
Results found: {len(results)} rows

Suggest 4 specific, actionable follow-up questions that would provide deeper insights.
Make them natural and conversational.
Return only a JSON array of questions, no other text."""

        try:
            response = await self.client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a business intelligence assistant. Suggest relevant follow-up questions."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=300
            )

            content = response.choices[0].message.content.strip()

            # Try to parse as JSON array
            try:
                # Remove markdown code blocks if present
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                suggestions = json.loads(content)
                if isinstance(suggestions, list) and len(suggestions) >= 4:
                    return suggestions[:4]
            except:
                pass

            return self._get_default_suggestions(query_type)

        except Exception as e:
            print(f"LLM suggestions error: {e}")
            return self._get_default_suggestions(query_type)

    async def generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        Generate vector embedding for semantic search
        """
        if not self.client:
            return None

        try:
            response = await self.client.embeddings.create(
                model=settings.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Embedding error: {e}")
            return None

    def _format_schema_context(self, schema_context: Dict[str, Any]) -> str:
        """Format database schema for LLM prompt"""
        tables = schema_context.get("tables", {})

        schema_str = ""
        for table_name, columns in tables.items():
            schema_str += f"\n{table_name}:\n"
            for col in columns:
                schema_str += f"  - {col['name']} ({col['type']})\n"

        return schema_str

    def _extract_query_params(self, sql_query: str) -> Dict[str, Any]:
        """Extract parameters from SQL query"""
        params = {}
        if ":tenant_id" in sql_query:
            params["tenant_id"] = None  # Will be filled in at runtime
        if ":organization_id" in sql_query:
            params["organization_id"] = None
        if ":start_date" in sql_query:
            params["start_date"] = None
        if ":end_date" in sql_query:
            params["end_date"] = None
        return params

    def _extract_tables(self, sql_query: str) -> List[str]:
        """Extract table names from SQL query"""
        # Simple extraction - can be improved
        from_keywords = ["FROM", "JOIN"]
        tables = []

        for keyword in from_keywords:
            if keyword in sql_query:
                parts = sql_query.split(keyword)
                for part in parts[1:]:
                    table = part.strip().split()[0]
                    if table and not table.startswith(":"):
                        tables.append(table)

        return list(set(tables))

    async def _generate_sql_fallback(
        self,
        natural_query: str,
        query_type: str
    ) -> Dict[str, Any]:
        """Fallback SQL generation without LLM"""
        # This would use the template-based approach from the original RAG service
        # For now, return a simple placeholder
        return {
            "sql_query": "SELECT 1 as placeholder",
            "query_params": {},
            "tables_accessed": []
        }

    def _generate_summary_fallback(
        self,
        query: str,
        query_type: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """Fallback summary generation"""
        if not results:
            return f"No data found for your query about {query_type.replace('_', ' ')}."

        count = len(results)
        if query_type == "sales_analytics":
            return f"Found {count} sales records in the selected period."
        elif query_type == "expense_analytics":
            return f"Found {count} expense records across different categories."
        elif query_type == "cash_flow":
            return f"Retrieved cash flow information across {count} accounts."
        else:
            return f"Found {count} records for your query."

    def _get_default_suggestions(self, query_type: str) -> List[str]:
        """Get default follow-up suggestions"""
        suggestions_map = {
            "sales_analytics": [
                "What are my top-selling products?",
                "Show sales trends over time",
                "Who are my best customers?",
                "Compare this month to last month"
            ],
            "expense_analytics": [
                "What are my largest expenses?",
                "Show expense trends",
                "Break down by category",
                "Compare to budget"
            ],
            "cash_flow": [
                "Show recent transactions",
                "Cash flow trends this month",
                "Which accounts have most balance?",
                "Forecast cash position"
            ],
            "inventory": [
                "What products are low in stock?",
                "Inventory value summary",
                "Top-selling items",
                "Restocking recommendations"
            ]
        }

        return suggestions_map.get(
            query_type,
            [
                "Show me more details",
                "Export this data",
                "Create a chart",
                "Set up alerts"
            ]
        )


# Singleton instance
llm_service = LLMService()
