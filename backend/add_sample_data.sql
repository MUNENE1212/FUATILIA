-- Sample Data for BI BOT Testing
-- Run this to populate the database with test data

-- Sample Sales Data
INSERT INTO sales (tenant_id, organization_id, total_amount, status, payment_method, created_at)
VALUES
(1, 1, 1500.00, 'completed', 'cash', '2026-01-10 10:00:00'),
(1, 1, 2300.00, 'completed', 'mpesa', '2026-01-11 14:30:00'),
(1, 1, 1800.00, 'completed', 'cash', '2026-01-12 09:15:00'),
(1, 1, 3200.00, 'completed', 'card', '2026-01-13 16:45:00'),
(1, 1, 2100.00, 'completed', 'mpesa', '2026-01-13 11:20:00'),
(1, 1, 2900.00, 'completed', 'cash', '2026-01-12 15:30:00'),
(1, 1, 1750.00, 'completed', 'mpesa', '2026-01-10 13:00:00'),
(1, 1, 2500.00, 'completed', 'card', '2026-01-11 10:45:00');

-- Sample Expenses Data
INSERT INTO expenses (tenant_id, organization_id, amount, category, description, vendor, payment_status, expense_date)
VALUES
(1, 1, 500.00, 'rent', 'January office rent', 'Landlord Ltd', 'paid', '2026-01-01'),
(1, 1, 150.00, 'utilities', 'Electricity bill', 'KPLC', 'paid', '2026-01-05'),
(1, 1, 200.00, 'supplies', 'Office supplies', 'Stationery Store', 'paid', '2026-01-08'),
(1, 1, 300.00, 'salaries', 'Staff salary - part 1', 'Various', 'paid', '2026-01-10'),
(1, 1, 250.00, 'salaries', 'Staff salary - part 2', 'Various', 'paid', '2026-01-15'),
(1, 1, 180.00, 'transport', 'Fuel and delivery', 'Gas Station', 'paid', '2026-01-07'),
(1, 1, 120.00, 'marketing', 'Social media ads', 'Meta Ads', 'paid', '2026-01-03'),
(1, 1, 90.00, 'maintenance', 'Office repairs', 'Repair Co', 'paid', '2026-01-12');

-- Sample Items/Inventory
INSERT INTO items (tenant_id, organization_id, name, quantity, buying_price, selling_price, unit, created_at)
VALUES
(1, 1, 'Product A', 50, 100.00, 150.00, 'piece', '2026-01-01'),
(1, 1, 'Product B', 30, 200.00, 300.00, 'piece', '2026-01-01'),
(1, 1, 'Product C', 20, 150.00, 250.00, 'piece', '2026-01-01'),
(1, 1, 'Product D', 15, 180.00, 280.00, 'piece', '2026-01-01'),
(1, 1, 'Service X', 100, 50.00, 100.00, 'hour', '2026-01-01');

-- Sample Cash Accounts
INSERT INTO cash_accounts (tenant_id, organization_id, name, account_type, current_balance, currency, is_active, created_at)
VALUES
(1, 1, 'Main Cash Box', 'cash_box', 5000.00, 'KES', true, '2026-01-01'),
(1, 1, 'Bank Account - Equity', 'bank_account', 15000.00, 'KES', true, '2026-01-01'),
(1, 1, 'M-Pesa Business', 'mobile_money', 3000.00, 'KES', true, '2026-01-01'),
(1, 1, 'Petty Cash', 'petty_cash', 500.00, 'KES', true, '2026-01-01');

-- Sample Cash Transactions
INSERT INTO cash_transactions (tenant_id, account_id, transaction_type, transaction_number, amount, balance_before, balance_after, description, transaction_date, recorded_by)
VALUES
(1, 1, 'DEPOSIT', 'TXN-2026-001', 2000.00, 3000.00, 5000.00, 'Daily sales deposit', '2026-01-10', 1),
(1, 1, 'WITHDRAWAL', 'TXN-2026-002', 500.00, 5000.00, 4500.00, 'Office supplies payment', '2026-01-11', 1),
(1, 2, 'DEPOSIT', 'TXN-2026-003', 5000.00, 10000.00, 15000.00, 'Transfer from M-Pesa', '2026-01-12', 1),
(1, 3, 'DEPOSIT', 'TXN-2026-004', 1000.00, 2000.00, 3000.00, 'M-Pesa payments', '2026-01-13', 1);

-- Knowledge Base Entries
INSERT INTO bibot_knowledge (tenant_id, organization_id, title, content, category, knowledge_type, is_published, created_at)
VALUES
(1, 1, 'Sales Metrics Guide', 'Total Revenue: SUM of all sales amounts. Average Sale: Total Revenue / COUNT of sales. Best Selling Day: Day with highest total sales amount.', 'sales_analytics', 'documentation', true, NOW()),
(1, 1, 'Expense Tracking', 'Major expense categories: rent, utilities, salaries, supplies, marketing, transport, maintenance, insurance, taxes. Always categorize expenses for better financial tracking and tax reporting.', 'expense_analytics', 'documentation', true, NOW()),
(1, 1, 'Cash Flow Management', 'Cash Flow = Total Inflows (deposits) - Total Outflows (withdrawals). Positive cash flow = business generating more cash than spending. Monitor cash accounts daily to ensure liquidity.', 'cash_flow', 'documentation', true, NOW()),
(1, 1, 'Inventory Management', 'Key inventory metrics: stock levels, reorder points (when quantity < 10), inventory turnover ratio (cost of goods sold / average inventory). Low stock items need immediate reordering.', 'inventory', 'documentation', true, NOW()),
(1, 1, 'Profit Calculation', 'Gross Profit = Total Revenue - Cost of Goods Sold. Net Profit = Gross Profit - Operating Expenses (rent, utilities, salaries, etc.). Track profit margins to ensure business sustainability.', 'performance', 'documentation', true, NOW()),
(1, 1, 'Customer Insights', 'Customer Lifetime Value = Average purchase amount × Purchase frequency × Customer lifespan. Best customers identified by total purchase amount and frequency of purchases.', 'customer_insights', 'documentation', true, NOW());
