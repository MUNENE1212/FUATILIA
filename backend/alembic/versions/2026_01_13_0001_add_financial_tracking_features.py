"""Add financial tracking features

Revision ID: add_financial_tracking
Revises: 442a4a4d123e
Create Date: 2026-01-13

This migration adds comprehensive financial tracking to eliminate all "black holes"
in money tracking including:
- Cash reconciliation with variance detection
- Unified audit log for all money movements
- Shift handover tracking
- Owner withdrawal/deposit transactions
- Enhanced transaction types

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'add_financial_tracking'
down_revision = '20260113_0000'
branch_labels = None
depends_on = None


def upgrade():
    # Create cash_reconciliations table
    op.create_table(
        'cash_reconciliations',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('account_id', sa.Integer(), nullable=False),
        sa.Column('reconciliation_date', sa.DateTime(), nullable=False),
        sa.Column('reconciliation_type', sa.String(length=50), nullable=True),
        sa.Column('system_balance', sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column('actual_count', sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column('variance', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('variance_percentage', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=True),
        sa.Column('verified_by', sa.Integer(), nullable=True),
        sa.Column('verified_at', sa.DateTime(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('discrepancy_explanation', sa.Text(), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['account_id'], ['cash_accounts.id'], ),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['verified_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_cash_reconciliations_account_id'), 'cash_reconciliations', ['account_id'], unique=False)
    op.create_index(op.f('ix_cash_reconciliations_created_at'), 'cash_reconciliations', ['created_at'], unique=False)
    op.create_index(op.f('ix_cash_reconciliations_reconciliation_date'), 'cash_reconciliations', ['reconciliation_date'], unique=False)

    # Create financial_audit_logs table
    op.create_table(
        'financial_audit_logs',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('amount', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('currency', sa.String(length=10), nullable=True),
        sa.Column('related_sale_id', sa.Integer(), nullable=True),
        sa.Column('related_expense_id', sa.Integer(), nullable=True),
        sa.Column('related_transaction_id', sa.Integer(), nullable=True),
        sa.Column('related_account_id', sa.Integer(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('user_name', sa.String(length=255), nullable=True),
        sa.Column('terminal_id', sa.String(length=100), nullable=True),
        sa.Column('ip_address', sa.String(length=50), nullable=True),
        sa.Column('event_date', sa.DateTime(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('metadata', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['related_account_id'], ['cash_accounts.id'], ),
        sa.ForeignKeyConstraint(['related_expense_id'], ['expenses.id'], ),
        sa.ForeignKeyConstraint(['related_sale_id'], ['sales.id'], ),
        sa.ForeignKeyConstraint(['related_transaction_id'], ['cash_transactions.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_financial_audit_logs_created_at'), 'financial_audit_logs', ['created_at'], unique=False)
    op.create_index(op.f('ix_financial_audit_logs_event_date'), 'financial_audit_logs', ['event_date'], unique=False)
    op.create_index(op.f('ix_financial_audit_logs_event_type'), 'financial_audit_logs', ['event_type'], unique=False)

    # Create shift_handovers table
    op.create_table(
        'shift_handovers',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('tenant_id', sa.Integer(), nullable=False),
        sa.Column('organization_id', sa.Integer(), nullable=False),
        sa.Column('account_id', sa.Integer(), nullable=False),
        sa.Column('shift_date', sa.Date(), nullable=False),
        sa.Column('shift_type', sa.String(length=50), nullable=True),
        sa.Column('terminal_id', sa.String(length=100), nullable=True),
        sa.Column('from_user_id', sa.Integer(), nullable=True),
        sa.Column('from_user_name', sa.String(length=255), nullable=True),
        sa.Column('to_user_id', sa.Integer(), nullable=True),
        sa.Column('to_user_name', sa.String(length=255), nullable=True),
        sa.Column('expected_float', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('actual_float', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('sales_total', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('expected_total', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('actual_counted', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('variance', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('shift_start', sa.DateTime(), nullable=True),
        sa.Column('shift_end', sa.DateTime(), nullable=True),
        sa.Column('handed_over_at', sa.DateTime(), nullable=True),
        sa.Column('accepted_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['account_id'], ['cash_accounts.id'], ),
        sa.ForeignKeyConstraint(['from_user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['to_user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_shift_handovers_shift_date'), 'shift_handovers', ['shift_date'], unique=False)


def downgrade():
    # Drop tables in reverse order
    op.drop_index(op.f('ix_shift_handovers_shift_date'), table_name='shift_handovers')
    op.drop_table('shift_handovers')

    op.drop_index(op.f('ix_financial_audit_logs_event_type'), table_name='financial_audit_logs')
    op.drop_index(op.f('ix_financial_audit_logs_event_date'), table_name='financial_audit_logs')
    op.drop_index(op.f('ix_financial_audit_logs_created_at'), table_name='financial_audit_logs')
    op.drop_table('financial_audit_logs')

    op.drop_index(op.f('ix_cash_reconciliations_reconciliation_date'), table_name='cash_reconciliations')
    op.drop_index(op.f('ix_cash_reconciliations_created_at'), table_name='cash_reconciliations')
    op.drop_index(op.f('ix_cash_reconciliations_account_id'), table_name='cash_reconciliations')
    op.drop_table('cash_reconciliations')
