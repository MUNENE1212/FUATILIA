"""
Database Views for Metabase Analytics

Creates SQL views that simplify querying for analytics and BI tools.
These views provide pre-aggregated and optimized data structures
for common analytics queries.

Migration Version: 001
Created: 2025-01-20
"""

CREATE_VIEWS_SQL = """
-- ============================================
-- View: v_daily_sales
-- Purpose: Aggregated daily sales data for trend analysis
-- ============================================
CREATE OR REPLACE VIEW v_daily_sales AS
SELECT
    s.tenant_id,
    DATE(s.created_at) as sale_date,
    COUNT(DISTINCT s.id) as transaction_count,
    SUM(s.total_amount) as total_revenue,
    SUM(s.total_amount - COALESCE(s.discount_amount, 0)) as net_revenue,
    AVG(s.total_amount) as avg_transaction_value,
    COUNT(DISTINCT s.customer_id) as unique_customers,
    SUM(CASE WHEN s.payment_method = 'cash' THEN s.total_amount ELSE 0 END) as cash_revenue,
    SUM(CASE WHEN s.payment_method = 'mpesa' THEN s.total_amount ELSE 0 END) as mpesa_revenue,
    SUM(CASE WHEN s.payment_method = 'card' THEN s.total_amount ELSE 0 END) as card_revenue,
    SUM(CASE WHEN s.payment_method = 'credit' THEN s.total_amount ELSE 0 END) as credit_revenue,
    COUNT(CASE WHEN s.payment_method = 'cash' THEN 1 END) as cash_transactions,
    COUNT(CASE WHEN s.payment_method = 'mpesa' THEN 1 END) as mpesa_transactions,
    COUNT(CASE WHEN s.payment_method = 'card' THEN 1 END) as card_transactions,
    COUNT(CASE WHEN s.payment_method = 'credit' THEN 1 END) as credit_transactions
FROM sales s
WHERE s.status != 'cancelled'
GROUP BY
    s.tenant_id,
    DATE(s.created_at);


-- ============================================
-- View: v_inventory_health
-- Purpose: Current inventory status and health indicators
-- ============================================
CREATE OR REPLACE VIEW v_inventory_health AS
SELECT
    i.tenant_id,
    p.id as product_id,
    p.name as product_name,
    p.sku,
    c.name as category_name,
    i.quantity as current_stock,
    i.reorder_point,
    i.max_stock_level,
    i.quantity * p.cost_price as stock_value,
    CASE
        WHEN i.quantity = 0 THEN 'out_of_stock'
        WHEN i.quantity <= i.reorder_point THEN 'low_stock'
        ELSE 'in_stock'
    END as stock_status,
    CASE
        WHEN i.quantity <= i.reorder_point THEN i.reorder_point - i.quantity
        ELSE 0
    END as reorder_quantity,
    -- Calculate average daily sales for turnover estimation
    COALESCE(
        (SELECT AVG(daily_qty)
         FROM (
             SELECT DATE(si2.created_at) as sale_date, SUM(si2.quantity) as daily_qty
             FROM sale_items si2
             JOIN sales s2 ON si2.sale_id = s2.id
             WHERE si2.product_id = p.id
               AND s2.created_at >= CURRENT_DATE - INTERVAL '30 days'
               AND s2.status != 'cancelled'
             GROUP BY DATE(si2.created_at)
         ) daily_sales),
        0
    ) as avg_daily_sales,
    -- Estimated days until stockout
    CASE
        WHEN COALESCE(
            (SELECT AVG(daily_qty)
             FROM (
                 SELECT DATE(si3.created_at) as sale_date, SUM(si3.quantity) as daily_qty
                 FROM sale_items si3
                 JOIN sales s3 ON si3.sale_id = s3.id
                 WHERE si3.product_id = p.id
                   AND s3.created_at >= CURRENT_DATE - INTERVAL '30 days'
                   AND s3.status != 'cancelled'
                 GROUP BY DATE(si3.created_at)
             ) daily_sales_30),
            0
        ) = 0 THEN NULL
        ELSE FLOOR(i.quantity / (
            SELECT AVG(daily_qty)
            FROM (
                SELECT DATE(si4.created_at) as sale_date, SUM(si4.quantity) as daily_qty
                FROM sale_items si4
                JOIN sales s4 ON si4.sale_id = s4.id
                WHERE si4.product_id = p.id
                  AND s4.created_at >= CURRENT_DATE - INTERVAL '30 days'
                  AND s4.status != 'cancelled'
                GROUP BY DATE(si4.created_at)
            ) daily_sales_avg
        ))
    END as days_until_stockout,
    -- Last sale date
    (SELECT MAX(s5.created_at)
     FROM sale_items si5
     JOIN sales s5 ON si5.sale_id = s5.id
     WHERE si5.product_id = p.id
       AND s5.status != 'cancelled'
    ) as last_sale_date
FROM inventory i
JOIN products p ON i.product_id = p.id
LEFT JOIN categories c ON p.category_id = c.id
WHERE p.is_active = true;


-- ============================================
-- View: v_customer_metrics
-- Purpose: Customer analytics and behavior metrics
-- ============================================
CREATE OR REPLACE VIEW v_customer_metrics AS
SELECT
    c.tenant_id,
    c.id as customer_id,
    c.name as customer_name,
    c.email,
    c.phone,
    c.customer_type,
    c.credit_limit,
    c.created_at as customer_since,
    -- Purchase metrics
    COUNT(DISTINCT s.id) as total_transactions,
    COALESCE(SUM(s.total_amount), 0) as total_revenue,
    COALESCE(AVG(s.total_amount), 0) as avg_transaction_value,
    MAX(s.created_at) as last_purchase_date,
    MIN(s.created_at) as first_purchase_date,
    -- Days as customer
    CURRENT_DATE - c.created_at::date as days_as_customer,
    -- Days since last purchase
    CASE
        WHEN MAX(s.created_at) IS NULL THEN NULL
        ELSE CURRENT_DATE - MAX(s.created_at)::date
    END as days_since_last_purchase,
    -- Purchase frequency (average days between purchases)
    CASE
        WHEN COUNT(DISTINCT s.id) <= 1 THEN NULL
        ELSE (MAX(s.created_at)::date - MIN(s.created_at)::date)::float / (COUNT(DISTINCT s.id) - 1)
    END as avg_days_between_purchases,
    -- Credit status
    CASE
        WHEN c.credit_limit = 0 THEN 'no_credit'
        WHEN COALESCE(outstanding.amount_due, 0) = 0 THEN 'good_standing'
        WHEN COALESCE(outstanding.amount_due, 0) > c.credit_limit * 0.9 THEN 'overdue'
        ELSE 'watch'
    END as credit_status,
    -- Outstanding balance
    COALESCE(outstanding.amount_due, 0) as outstanding_balance,
    -- Customer lifetime value estimate (simple: total revenue to date)
    COALESCE(SUM(s.total_amount), 0) as customer_lifetime_value,
    -- RFM-like scoring
    NTILE(5) OVER (
        PARTITION BY c.tenant_id
        ORDER BY COALESCE(SUM(s.total_amount), 0) DESC
    ) as monetary_score,
    NTILE(5) OVER (
        PARTITION BY c.tenant_id
        ORDER BY COUNT(DISTINCT s.id) DESC
    ) as frequency_score
FROM customers c
LEFT JOIN sales s ON c.id = s.customer_id AND s.status != 'cancelled'
LEFT JOIN (
    SELECT
        customer_id,
        SUM(amount_due) as amount_due
    FROM receivables
    WHERE status = 'pending'
    GROUP BY customer_id
) outstanding ON c.id = outstanding.customer_id
GROUP BY
    c.id,
    c.tenant_id,
    c.name,
    c.email,
    c.phone,
    c.customer_type,
    c.credit_limit,
    c.created_at,
    outstanding.amount_due;


-- ============================================
-- View: v_cash_flow
-- Purpose: Financial cash flow movements
-- ============================================
CREATE OR REPLACE VIEW v_cash_flow AS
SELECT
    t.tenant_id,
    t.id as transaction_id,
    t.created_at,
    DATE(t.created_at) as transaction_date,
    t.transaction_type,
    t.amount,
    t.description,
    t.reference_number,
    a.id as account_id,
    a.name as account_name,
    a.account_type,
    CASE
        WHEN t.transaction_type = 'income' THEN t.amount
        ELSE 0
    END as income_amount,
    CASE
        WHEN t.transaction_type = 'expense' THEN t.amount
        ELSE 0
    END as expense_amount,
    CASE
        WHEN t.transaction_type = 'income' THEN t.amount
        WHEN t.transaction_type = 'expense' THEN -t.amount
        ELSE 0
    END as net_amount,
    -- Category information
    CASE
        WHEN t.transaction_type = 'income' THEN ic.name
        WHEN t.transaction_type = 'expense' THEN ec.name
        ELSE NULL
    END as category_name,
    -- Running balance (calculated per account)
    SUM(CASE
        WHEN t.transaction_type = 'income' THEN t.amount
        WHEN t.transaction_type = 'expense' THEN -t.amount
        ELSE 0
    END) OVER (
        PARTITION BY t.account_id
        ORDER BY t.created_at, t.id
    ) as running_balance,
    -- Related entity
    t.related_sale_id,
    t.related_purchase_id
FROM transactions t
JOIN accounts a ON t.account_id = a.id
LEFT JOIN income_categories ic ON t.category_id = ic.id AND t.transaction_type = 'income'
LEFT JOIN expense_categories ec ON t.category_id = ec.id AND t.transaction_type = 'expense'
WHERE t.status = 'completed';


-- ============================================
-- View: v_product_performance
-- Purpose: Product sales performance metrics
-- ============================================
CREATE OR REPLACE VIEW v_product_performance AS
SELECT
    p.tenant_id,
    p.id as product_id,
    p.name as product_name,
    p.sku,
    c.name as category_name,
    p.unit_price,
    p.cost_price,
    p.unit_price - p.cost_price as gross_margin,
    CASE
        WHEN p.unit_price > 0 THEN ROUND(100.0 * (p.unit_price - p.cost_price) / p.unit_price, 2)
        ELSE 0
    END as margin_percentage,
    -- Sales metrics (last 30 days)
    COALESCE(sales_30d.qty_sold, 0) as qty_sold_30d,
    COALESCE(sales_30d.revenue, 0) as revenue_30d,
    COALESCE(sales_30d.transactions, 0) as transactions_30d,
    -- Sales metrics (last 90 days)
    COALESCE(sales_90d.qty_sold, 0) as qty_sold_90d,
    COALESCE(sales_90d.revenue, 0) as revenue_90d,
    -- Sales metrics (all time)
    COALESCE(sales_all.qty_sold, 0) as qty_sold_all_time,
    COALESCE(sales_all.revenue, 0) as revenue_all_time,
    -- Rank by revenue (last 30 days)
    RANK() OVER (
        PARTITION BY p.tenant_id
        ORDER BY COALESCE(sales_30d.revenue, 0) DESC
    ) as revenue_rank_30d,
    -- Inventory status
    i.quantity as current_stock,
    i.reorder_point,
    CASE
        WHEN i.quantity = 0 THEN 'out_of_stock'
        WHEN i.quantity <= i.reorder_point THEN 'low_stock'
        ELSE 'in_stock'
    END as stock_status
FROM products p
LEFT JOIN categories c ON p.category_id = c.id
LEFT JOIN inventory i ON p.id = i.product_id
-- Last 30 days sales
LEFT JOIN (
    SELECT
        si.product_id,
        SUM(si.quantity) as qty_sold,
        SUM(si.total_price) as revenue,
        COUNT(DISTINCT si.sale_id) as transactions
    FROM sale_items si
    JOIN sales s ON si.sale_id = s.id
    WHERE s.created_at >= CURRENT_DATE - INTERVAL '30 days'
      AND s.status != 'cancelled'
    GROUP BY si.product_id
) sales_30d ON p.id = sales_30d.product_id
-- Last 90 days sales
LEFT JOIN (
    SELECT
        si.product_id,
        SUM(si.quantity) as qty_sold,
        SUM(si.total_price) as revenue
    FROM sale_items si
    JOIN sales s ON si.sale_id = s.id
    WHERE s.created_at >= CURRENT_DATE - INTERVAL '90 days'
      AND s.status != 'cancelled'
    GROUP BY si.product_id
) sales_90d ON p.id = sales_90d.product_id
-- All time sales
LEFT JOIN (
    SELECT
        si.product_id,
        SUM(si.quantity) as qty_sold,
        SUM(si.total_price) as revenue
    FROM sale_items si
    JOIN sales s ON si.sale_id = s.id
    WHERE s.status != 'cancelled'
    GROUP BY si.product_id
) sales_all ON p.id = sales_all.product_id
WHERE p.is_active = true;


-- ============================================
-- View: v_hourly_sales
-- Purpose: Sales distribution by hour (for staffing decisions)
-- ============================================
CREATE OR REPLACE VIEW v_hourly_sales AS
SELECT
    s.tenant_id,
    EXTRACT(HOUR FROM s.created_at) as sale_hour,
    COUNT(DISTINCT s.id) as transaction_count,
    SUM(s.total_amount) as total_revenue,
    AVG(s.total_amount) as avg_transaction,
    COUNT(DISTINCT s.customer_id) as unique_customers,
    -- Day of week breakdown
    EXTRACT(DOW FROM s.created_at) as day_of_week,
    TO_CHAR(s.created_at, 'Day') as day_name
FROM sales s
WHERE s.status != 'cancelled'
GROUP BY
    s.tenant_id,
    EXTRACT(HOUR FROM s.created_at),
    EXTRACT(DOW FROM s.created_at),
    TO_CHAR(s.created_at, 'Day');


-- ============================================
-- View: v_receivables_aging
-- Purpose: Aged receivables analysis
-- ============================================
CREATE OR REPLACE VIEW v_receivables_aging AS
SELECT
    r.tenant_id,
    r.id as receivable_id,
    r.customer_id,
    c.name as customer_name,
    r.sale_id,
    r.amount_due,
    r.amount_paid,
    r.amount_due - r.amount_paid as outstanding_balance,
    r.due_date,
    r.created_at as invoice_date,
    CURRENT_DATE - r.due_date as days_overdue,
    CASE
        WHEN r.amount_due - r.amount_paid <= 0 THEN 'paid'
        WHEN CURRENT_DATE <= r.due_date THEN 'current'
        WHEN CURRENT_DATE - r.due_date BETWEEN 1 AND 30 THEN '1-30_days'
        WHEN CURRENT_DATE - r.due_date BETWEEN 31 AND 60 THEN '31-60_days'
        WHEN CURRENT_DATE - r.due_date BETWEEN 61 AND 90 THEN '61-90_days'
        ELSE 'over_90_days'
    END as aging_bucket,
    r.status,
    r.notes
FROM receivables r
JOIN customers c ON r.customer_id = c.id
WHERE r.status != 'paid';


-- ============================================
-- Grant permissions (adjust as needed)
-- ============================================
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO metabase_user;
-- GRANT SELECT ON v_daily_sales TO metabase_user;
-- GRANT SELECT ON v_inventory_health TO metabase_user;
-- GRANT SELECT ON v_customer_metrics TO metabase_user;
-- GRANT SELECT ON v_cash_flow TO metabase_user;
-- GRANT SELECT ON v_product_performance TO metabase_user;
-- GRANT SELECT ON v_hourly_sales TO metabase_user;
-- GRANT SELECT ON v_receivables_aging TO metabase_user;
"""


DROP_VIEWS_SQL = """
-- Drop views in reverse order (for rollback)
DROP VIEW IF EXISTS v_receivables_aging CASCADE;
DROP VIEW IF EXISTS v_hourly_sales CASCADE;
DROP VIEW IF EXISTS v_product_performance CASCADE;
DROP VIEW IF EXISTS v_cash_flow CASCADE;
DROP VIEW IF EXISTS v_customer_metrics CASCADE;
DROP VIEW IF EXISTS v_inventory_health CASCADE;
DROP VIEW IF EXISTS v_daily_sales CASCADE;
"""


def upgrade():
    """Create analytics views"""
    # This would be called by the migration framework
    # For now, this is a reference implementation
    pass


def downgrade():
    """Drop analytics views"""
    # This would be called by the migration framework
    # For now, this is a reference implementation
    pass


if __name__ == "__main__":
    # For manual execution
    print("Analytics Views Migration")
    print("=" * 50)
    print("\nTo create views, execute:")
    print(CREATE_VIEWS_SQL)
    print("\nTo drop views, execute:")
    print(DROP_VIEWS_SQL)
