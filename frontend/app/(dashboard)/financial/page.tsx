/**
 * Financial Dashboard Page
 *
 * Main financial management dashboard displaying:
 * - Summary cards (Cash on hand, Bank balance, Receivables, Payables)
 * - Cash flow chart for the last 7 days
 * - Recent transactions list
 * - Quick action buttons
 *
 * WHY: Provides business owners with a clear overview of their financial
 * health and quick access to common financial operations.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { PageWrapper, EmptyState } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  DollarSign,
  Building2,
  TrendingUp,
  TrendingDown,
  ArrowUpRight,
  ArrowDownRight,
  Receipt,
  ArrowRightLeft,
  FileText,
  Wallet,
  CreditCard,
  ChevronRight,
} from 'lucide-react';
import type {
  FinancialSummary,
  CashFlowPoint,
  Transaction,
} from '@/lib/types/financial';
import { formatCurrency, getTransactionTypeLabel } from '@/lib/types/financial';

/**
 * Stat card component for displaying key financial metrics
 */
interface StatCardProps {
  title: string;
  value: string;
  change?: string;
  changeType?: 'positive' | 'negative' | 'neutral';
  icon: React.ComponentType<{ className?: string }>;
  iconBgColor?: string;
  iconColor?: string;
}

function StatCard({
  title,
  value,
  change,
  changeType = 'neutral',
  icon: Icon,
  iconBgColor = 'bg-indigo-100',
  iconColor = 'text-indigo-600',
}: StatCardProps) {
  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex items-center justify-between">
          <div className="flex-1">
            <p className="text-sm font-medium text-gray-500">{title}</p>
            <p className="mt-2 text-2xl font-bold text-gray-900">{value}</p>
            {change && (
              <div className="mt-2 flex items-center gap-1">
                {changeType === 'positive' && <TrendingUp className="h-4 w-4 text-green-500" />}
                {changeType === 'negative' && <TrendingDown className="h-4 w-4 text-red-500" />}
                <span
                  className={`text-sm font-medium ${
                    changeType === 'positive'
                      ? 'text-green-600'
                      : changeType === 'negative'
                      ? 'text-red-600'
                      : 'text-gray-500'
                  }`}
                >
                  {change}
                </span>
              </div>
            )}
          </div>
          <div className={`rounded-full ${iconBgColor} p-3`}>
            <Icon className={`h-6 w-6 ${iconColor}`} />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

/**
 * Cash flow bar chart component (simple CSS-based chart)
 */
interface CashFlowChartProps {
  data: CashFlowPoint[];
}

function CashFlowChart({ data }: CashFlowChartProps) {
  if (!data || data.length === 0) {
    return (
      <EmptyState
        icon={TrendingUp}
        title="No cash flow data"
        description="Cash flow data will appear here once transactions are recorded"
      />
    );
  }

  // Find max value for scaling
  const maxAmount = Math.max(...data.map((d) => Math.max(d.income, d.expense)), 1);

  return (
    <div className="space-y-4">
      {/* Legend */}
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2">
          <div className="h-3 w-3 rounded-sm bg-green-500" />
          <span className="text-sm text-gray-600">Income</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="h-3 w-3 rounded-sm bg-red-500" />
          <span className="text-sm text-gray-600">Expenses</span>
        </div>
      </div>

      {/* Chart */}
      <div className="flex items-end gap-2 h-48">
        {data.map((point, index) => (
          <div key={index} className="flex-1 flex flex-col items-center gap-1">
            <div className="flex items-end gap-1 h-32 w-full">
              {/* Income bar */}
              <div className="flex-1 bg-green-500 rounded-t transition-all hover:bg-green-600">
                <div
                  className="w-full bg-green-500 rounded-t"
                  style={{ height: `${(point.income / maxAmount) * 100}%`, minHeight: point.income > 0 ? '4px' : '0' }}
                />
              </div>
              {/* Expense bar */}
              <div className="flex-1 bg-red-500 rounded-t transition-all hover:bg-red-600">
                <div
                  className="w-full bg-red-500 rounded-t"
                  style={{ height: `${(point.expense / maxAmount) * 100}%`, minHeight: point.expense > 0 ? '4px' : '0' }}
                />
              </div>
            </div>
            <span className="text-xs text-gray-500 whitespace-nowrap">
              {new Date(point.date).toLocaleDateString('en-KE', { weekday: 'short' })}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

/**
 * Transaction list item component
 */
interface TransactionListItemProps {
  transaction: Transaction;
}

function TransactionListItem({ transaction }: TransactionListItemProps) {
  const isIncome = transaction.type === 'deposit' || transaction.type === 'transfer_in';

  return (
    <div className="flex items-center justify-between py-3 border-b border-gray-100 last:border-0">
      <div className="flex items-center gap-3">
        <div className={`rounded-full p-2 ${isIncome ? 'bg-green-100' : 'bg-red-100'}`}>
          {isIncome ? (
            <ArrowUpRight className={`h-4 w-4 text-green-600`} />
          ) : (
            <ArrowDownRight className={`h-4 w-4 text-red-600`} />
          )}
        </div>
        <div>
          <p className="text-sm font-medium text-gray-900">
            {transaction.description || getTransactionTypeLabel(transaction.type)}
          </p>
          <p className="text-xs text-gray-500">
            {transaction.account_name} - {new Date(transaction.created_at).toLocaleDateString()}
          </p>
        </div>
      </div>
      <div className="text-right">
        <p className={`text-sm font-semibold ${isIncome ? 'text-green-600' : 'text-red-600'}`}>
          {isIncome ? '+' : '-'}{formatCurrency(Math.abs(transaction.amount))}
        </p>
        <p className="text-xs text-gray-500">{transaction.reference}</p>
      </div>
    </div>
  );
}

/**
 * Quick action button component
 */
interface QuickActionProps {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  description: string;
  href?: string;
  onClick?: () => void;
}

function QuickAction({ icon: Icon, label, description, href, onClick }: QuickActionProps) {
  const content = (
    <div className="flex items-center gap-3 p-4 rounded-lg border border-gray-200 hover:border-indigo-300 hover:bg-gray-50 transition-colors cursor-pointer">
      <div className="rounded-full bg-indigo-100 p-2">
        <Icon className="h-5 w-5 text-indigo-600" />
      </div>
      <div className="flex-1 text-left">
        <p className="font-medium text-gray-900">{label}</p>
        <p className="text-xs text-gray-500">{description}</p>
      </div>
      <ChevronRight className="h-5 w-5 text-gray-400" />
    </div>
  );

  if (href) {
    return <Link href={href}>{content}</Link>;
  }

  return <button onClick={onClick} className="w-full text-left">{content}</button>;
}

/**
 * Main Financial Dashboard Page Component
 */
export default function FinancialDashboardPage() {
  const [summary, setSummary] = React.useState<FinancialSummary | null>(null);
  const [cashFlow, setCashFlow] = React.useState<CashFlowPoint[]>([]);
  const [recentTransactions, setRecentTransactions] = React.useState<Transaction[]>([]);
  const [loading, setLoading] = React.useState(true);

  // Fetch financial data on mount
  React.useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);

        // In development, use mock data
        // In production, these would be API calls:
        // const [summaryRes, cashFlowRes, transactionsRes] = await Promise.all([
        //   financialAPI.getSummary(),
        //   financialAPI.getCashFlow({ days: 7 }),
        //   financialAPI.getTransactions({ per_page: 5 }),
        // ]);

        // Mock data for development
        const mockSummary: FinancialSummary = {
          cash_on_hand: 45000,
          bank_balance: 125000,
          total_receivables: 15000,
          total_payables: 8000,
          today_income: 25000,
          today_expenses: 12000,
          net_cash_flow: 13000,
        };

        const mockCashFlow: CashFlowPoint[] = [
          { date: '2026-02-13', income: 15000, expense: 8000, net: 7000 },
          { date: '2026-02-14', income: 22000, expense: 5000, net: 17000 },
          { date: '2026-02-15', income: 18000, expense: 12000, net: 6000 },
          { date: '2026-02-16', income: 35000, expense: 15000, net: 20000 },
          { date: '2026-02-17', income: 12000, expense: 9000, net: 3000 },
          { date: '2026-02-18', income: 28000, expense: 7000, net: 21000 },
          { date: '2026-02-19', income: 25000, expense: 12000, net: 13000 },
        ];

        const mockTransactions: Transaction[] = [
          {
            id: 1,
            reference: 'TXN-001',
            account_id: 1,
            account_name: 'Main Cash',
            type: 'deposit',
            amount: 15000,
            balance_after: 45000,
            description: 'Sales collection',
            created_at: '2026-02-19T10:30:00Z',
          },
          {
            id: 2,
            reference: 'TXN-002',
            account_id: 1,
            account_name: 'Main Cash',
            type: 'withdrawal',
            amount: 5000,
            balance_after: 40000,
            description: 'Office supplies',
            created_at: '2026-02-19T09:15:00Z',
          },
          {
            id: 3,
            reference: 'TXN-003',
            account_id: 2,
            account_name: 'Bank Account',
            type: 'deposit',
            amount: 50000,
            balance_after: 125000,
            description: 'Customer payment',
            created_at: '2026-02-18T14:00:00Z',
          },
          {
            id: 4,
            reference: 'TXN-004',
            account_id: 2,
            account_name: 'Bank Account',
            type: 'transfer_out',
            amount: 10000,
            balance_after: 75000,
            description: 'Transfer to petty cash',
            created_at: '2026-02-18T11:30:00Z',
          },
          {
            id: 5,
            reference: 'TXN-005',
            account_id: 3,
            account_name: 'Petty Cash',
            type: 'transfer_in',
            amount: 10000,
            balance_after: 15000,
            description: 'Transfer from bank',
            created_at: '2026-02-18T11:30:00Z',
          },
        ];

        setSummary(mockSummary);
        setCashFlow(mockCashFlow);
        setRecentTransactions(mockTransactions);
      } catch (error) {
        console.error('Failed to fetch financial data:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  if (loading) {
    return (
      <PageWrapper title="Financial Management" description="Overview of your financial status">
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      title="Financial Management"
      description="Overview of your financial status"
      actions={
        <Link href="/financial/transactions">
          <Button variant="outline">
            <FileText className="h-4 w-4 mr-2" />
            View All Transactions
          </Button>
        </Link>
      }
    >
      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <StatCard
          title="Cash on Hand"
          value={formatCurrency(summary?.cash_on_hand || 0)}
          icon={Wallet}
          iconBgColor="bg-green-100"
          iconColor="text-green-600"
        />
        <StatCard
          title="Bank Balance"
          value={formatCurrency(summary?.bank_balance || 0)}
          icon={Building2}
          iconBgColor="bg-blue-100"
          iconColor="text-blue-600"
        />
        <StatCard
          title="Total Receivables"
          value={formatCurrency(summary?.total_receivables || 0)}
          icon={TrendingUp}
          iconBgColor="bg-yellow-100"
          iconColor="text-yellow-600"
          change="From credit sales"
          changeType="neutral"
        />
        <StatCard
          title="Total Payables"
          value={formatCurrency(summary?.total_payables || 0)}
          icon={CreditCard}
          iconBgColor="bg-red-100"
          iconColor="text-red-600"
          change="Outstanding bills"
          changeType="neutral"
        />
      </div>

      {/* Today's Summary */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3 mb-8">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-lg">Cash Flow (Last 7 Days)</CardTitle>
          </CardHeader>
          <CardContent>
            <CashFlowChart data={cashFlow} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Today&apos;s Summary</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg">
              <div className="flex items-center gap-2">
                <ArrowUpRight className="h-5 w-5 text-green-600" />
                <span className="text-sm text-gray-600">Income</span>
              </div>
              <span className="font-semibold text-green-600">
                {formatCurrency(summary?.today_income || 0)}
              </span>
            </div>
            <div className="flex items-center justify-between p-3 bg-red-50 rounded-lg">
              <div className="flex items-center gap-2">
                <ArrowDownRight className="h-5 w-5 text-red-600" />
                <span className="text-sm text-gray-600">Expenses</span>
              </div>
              <span className="font-semibold text-red-600">
                {formatCurrency(summary?.today_expenses || 0)}
              </span>
            </div>
            <div className="flex items-center justify-between p-3 bg-indigo-50 rounded-lg border-2 border-indigo-200">
              <div className="flex items-center gap-2">
                <DollarSign className="h-5 w-5 text-indigo-600" />
                <span className="text-sm font-medium text-gray-700">Net Flow</span>
              </div>
              <span className={`font-bold text-lg ${(summary?.net_cash_flow || 0) >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {formatCurrency(summary?.net_cash_flow || 0)}
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions and Recent Transactions */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Quick Actions */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Quick Actions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <QuickAction
              icon={Receipt}
              label="Record Expense"
              description="Log a new expense or bill"
              href="/financial/expenses"
            />
            <QuickAction
              icon={ArrowUpRight}
              label="Record Income"
              description="Log non-sale income"
              href="/financial/transactions"
            />
            <QuickAction
              icon={ArrowRightLeft}
              label="Transfer Funds"
              description="Move money between accounts"
              href="/financial/accounts"
            />
            <QuickAction
              icon={Building2}
              label="Manage Accounts"
              description="View and manage cash accounts"
              href="/financial/accounts"
            />
          </CardContent>
        </Card>

        {/* Recent Transactions */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-lg">Recent Transactions</CardTitle>
            <Link href="/financial/transactions">
              <Button variant="ghost" size="sm">
                View All
                <ChevronRight className="h-4 w-4 ml-1" />
              </Button>
            </Link>
          </CardHeader>
          <CardContent>
            {recentTransactions.length === 0 ? (
              <EmptyState
                icon={FileText}
                title="No transactions yet"
                description="Start recording transactions to see them here"
              />
            ) : (
              <div>
                {recentTransactions.map((transaction) => (
                  <TransactionListItem key={transaction.id} transaction={transaction} />
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </PageWrapper>
  );
}
