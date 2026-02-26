"""add_bibot_tables

Revision ID: 3b753caf8f3f
Revises: d5a069a731d9
Create Date: 2026-01-13 18:53:51.547431

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3b753caf8f3f'
down_revision: Union[str, None] = 'd5a069a731d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create bibot_conversations table
    op.create_table(
        'bibot_conversations',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('conversation_id', sa.String(length=100), nullable=False),
        sa.Column('context', sa.Text(), nullable=True),
        sa.Column('preferences', sa.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_pinned', sa.Boolean(), nullable=False),
        sa.Column('message_count', sa.Integer(), nullable=False),
        sa.Column('total_queries', sa.Integer(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('last_activity_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bibot_conversations_id'), 'bibot_conversations', ['id'])
    op.create_index(op.f('ix_bibot_conversations_last_activity_at'), 'bibot_conversations', ['last_activity_at'])
    op.create_index(op.f('ix_bibot_conversations_organization_id'), 'bibot_conversations', ['organization_id'])
    op.create_index(op.f('ix_bibot_conversations_tenant_id'), 'bibot_conversations', ['tenant_id'])
    op.create_index(op.f('ix_bibot_conversations_user_id'), 'bibot_conversations', ['user_id'])
    op.create_index('ix_bibot_conversations_conversation_id', 'bibot_conversations', ['conversation_id'], unique=True)

    # Create bibot_messages table
    op.create_table(
        'bibot_messages',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('conversation_id', sa.Integer(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('query_type', sa.String(length=50), nullable=True),
        sa.Column('query_status', sa.String(length=20), nullable=True),
        sa.Column('query_results', sa.JSON(), nullable=True),
        sa.Column('chart_config', sa.JSON(), nullable=True),
        sa.Column('sql_query', sa.Text(), nullable=True),
        sa.Column('sql_params', sa.JSON(), nullable=True),
        sa.Column('retrieved_contexts', sa.JSON(), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('processing_time_ms', sa.Integer(), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('is_helpful', sa.Boolean(), nullable=True),
        sa.Column('feedback', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['conversation_id'], ['bibot_conversations.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bibot_messages_id'), 'bibot_messages', ['id'])
    op.create_index(op.f('ix_bibot_messages_conversation_id'), 'bibot_messages', ['conversation_id'])
    op.create_index(op.f('ix_bibot_messages_tenant_id'), 'bibot_messages', ['tenant_id'])
    op.create_index(op.f('ix_bibot_messages_user_id'), 'bibot_messages', ['user_id'])

    # Create bi_queries table
    op.create_table(
        'bi_queries',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('query_id', sa.String(length=100), nullable=False),
        sa.Column('natural_language_query', sa.Text(), nullable=False),
        sa.Column('query_type', sa.String(length=50), nullable=False),
        sa.Column('generated_sql', sa.Text(), nullable=False),
        sa.Column('sql_parameters', sa.JSON(), nullable=True),
        sa.Column('tables_accessed', sa.JSON(), nullable=True),
        sa.Column('execution_status', sa.String(length=20), nullable=False),
        sa.Column('execution_time_ms', sa.Integer(), nullable=True),
        sa.Column('rows_returned', sa.Integer(), nullable=True),
        sa.Column('result_summary', sa.Text(), nullable=True),
        sa.Column('result_data', sa.JSON(), nullable=True),
        sa.Column('chart_suggestion', sa.JSON(), nullable=True),
        sa.Column('user_rating', sa.Integer(), nullable=True),
        sa.Column('user_feedback', sa.Text(), nullable=True),
        sa.Column('is_bookmarked', sa.Boolean(), nullable=False),
        sa.Column('model_used', sa.String(length=100), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bi_queries_id'), 'bi_queries', ['id'])
    op.create_index(op.f('ix_bi_queries_tenant_id'), 'bi_queries', ['tenant_id'])
    op.create_index(op.f('ix_bi_queries_organization_id'), 'bi_queries', ['organization_id'])
    op.create_index(op.f('ix_bi_queries_user_id'), 'bi_queries', ['user_id'])
    op.create_index('ix_bi_queries_query_id', 'bi_queries', ['query_id'], unique=True)

    # Create bibot_knowledge table
    op.create_table(
        'bibot_knowledge',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('tags', sa.JSON(), nullable=True),
        sa.Column('knowledge_type', sa.String(length=50), nullable=False),
        sa.Column('source', sa.String(length=255), nullable=True),
        sa.Column('embedding', sa.JSON(), nullable=True),
        sa.Column('embedding_model', sa.String(length=100), nullable=True),
        sa.Column('access_count', sa.Integer(), nullable=False),
        sa.Column('last_accessed_at', sa.DateTime(), nullable=True),
        sa.Column('helpful_count', sa.Integer(), nullable=False),
        sa.Column('not_helpful_count', sa.Integer(), nullable=False),
        sa.Column('is_published', sa.Boolean(), nullable=False),
        sa.Column('is_featured', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bibot_knowledge_id'), 'bibot_knowledge', ['id'])
    op.create_index(op.f('ix_bibot_knowledge_category'), 'bibot_knowledge', ['category'])
    op.create_index(op.f('ix_bibot_knowledge_tenant_id'), 'bibot_knowledge', ['tenant_id'])
    op.create_index(op.f('ix_bibot_knowledge_organization_id'), 'bibot_knowledge', ['organization_id'])


def downgrade() -> None:
    op.drop_table('bibot_knowledge')
    op.drop_table('bi_queries')
    op.drop_table('bibot_messages')
    op.drop_table('bibot_conversations')
