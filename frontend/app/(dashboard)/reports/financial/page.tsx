/**
 * Financial Report Page
 *
 * Comprehensive financial analytics with income vs expenses chart,
 * cash flow statement, profit/loss summary, and expense breakdown.
 *
 * WHY: Provides complete financial visibility to understand business
 * profitability and cash position.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import {
  DollarSign,
  TrendingUp,
  TrendingDown,
  Wallet,
  CreditCard,
  ArrowLeft,
  RefreshCw,
  ArrowUpRight,
  ArrowDownRight,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { EmptyState } from '@/components/dashboard/page-wrapper';
import {
  DateRangePicker,
  ReportCard,
  ChartContainer,
  BarChartWrapper,
  LineChartWrapper,
  PieChartWrapper,
  ExportButtons,
  CHART_COLORS,
  PIE_COLORS,
} from '@/components/reports';
import type { DateRangeFilter, FinancialReport, IncomeExpensePoint, ExportFormat } from '@/lib/types/reports';
import { getDateRangeFromPreset, formatReportCurrency, formatPercentage } from '@/lib/types/reports';
import { cn } from '@/lib/utils';

/**
 * Mock data for financial report (would come from API in production)
 */
const generateMockFinancialReport = (dateRange: DateRangeFilter): FinancialReport => {
  // Generate trend data
  const trend: IncomeExpensePoint[] = [];
  const startDate = new Date(dateRange.start_date);
  const endDate = new Date(dateRange.end_date);
  const daysDiff = Math.ceil((endDate.getTime() - startDate.getTime()) / (1000 * 60 * 60 * 24));

  for (let i = 0; i <= Math.min(daysDiff, 30); i++) {
    const date = new Date(startDate);
    date.setDate(date.getDate() + i);
    const income = Math.floor(Math.random() * 80000) + 40000;
    const expense = Math.floor(Math.random() * 40000) + 15000;
    trend.push({
      date: date.toISOString().split('T')[0],
      income,
      expense,
      net: income - expense,
      label: date.toLocaleDateString('en-US', { weekday: 'short', day: 'numeric' }),
    });
  }

  const totalIncome = trend.reduce((sum, t) => sum + t.income, 0);
  const totalExpense = trend.reduce((sum, t) => sum + t.expense, 0);

  return {
    date_range: dateRange,
    summary: {
      total_income: totalIncome,
      total_expenses: totalExpense,
      net_profit: totalIncome - totalExpense,
      profit_margin: ((totalIncome - totalExpense) / totalIncome) * 100,
      operating_income: totalIncome * 0.95,
      operating_expenses: totalExpense * 0.85,
      gross_profit: totalIncome - (totalIncome * 0.6),
    },
    income_expense_trend: trend,
    cash_flow: {
      opening_balance: 125000,
      cash_from_sales: totalIncome * 0.85,
      cash_from_other: totalIncome * 0.05,
      cash_to_suppliers: totalExpense * 0.6,
      operating_expenses: totalExpense * 0.25,
      net_cash_flow: (totalIncome * 0.9) - (totalExpense * 0.85),
      closing_balance: 125000 + ((totalIncome * 0.9) - (totalExpense * 0.85)),
    },
    expense_breakdown: [
      { category: 'Inventory Purchases', amount: totalExpense * 0.45, percentage: 45, transaction_count: 156 },
      { category: 'Staff Salaries', amount: totalExpense * 0.25, percentage: 25, transaction_count: 4 },
      { category: 'Rent & Utilities', amount: totalExpense * 0.12, percentage: 12, transaction_count: 8 },
      { category: 'Transport & Delivery', amount: totalExpense * 0.08, percentage: 8, transaction_count: 45 },
      { category: 'Marketing', amount: totalExpense * 0.05, percentage: 5, transaction_count: 12 },
      { category: 'Other Expenses', amount: totalExpense * 0.05, percentage: 5, transaction_count: 38 },
    ],
    generated_at: new Date().toISOString(),
  };
};

/**
 * Financial Report Page Component
 */
export default function FinancialReportPage() {
  const searchParams = useSearchParams();
  const viewMode = searchParams.get('view') || 'all';

  const [dateRange, setDateRange] = React.useState<DateRangeFilter>(
    getDateRangeFromPreset('this_month')
  );
  const [report, setReport] = React.useState<FinancialReport | null>(null);
  const [loading, setLoading] = React.useState(true);

  // Fetch report data
  const fetchReport = React.useCallback(async () => {
    setLoading(true);
    try {
      // In production: const response = await reportsAPI.getFinancialReport({ date_range: dateRange });
      await new Promise((resolve) => setTimeout(resolve, 500)); // Simulate API delay
      const mockData = generateMockFinancialReport(dateRange);
      setReport(mockData);
    } catch (error) {
      console.error('Failed to fetch financial report:', error);
    } finally {
      setLoading(false);
    }
  }, [dateRange]);

  React.useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  // Handle export
  const handleExport = async (format: ExportFormat) => {
    console.log(`Exporting financial report as ${format}`);
    alert(`Export to ${format.toUpperCase()} would be triggered here`);
  };

  // Prepare chart data
  const trendChartData = React.useMemo(() => {
    if (!report) return [];
    return report.income_expense_trend.map((point) => ({
      date: point.label || point.date,
      income: point.income,
      expense: point.expense,
      net: point.net,
    }));
  }, [report]);

  const expenseBreakdownData = React.useMemo(() => {
    if (!report) return [];
    return report.expense_breakdown.map((item) => ({
      name: item.category,
      value: item.amount,
    }));
  }, [report]);

  return (
    <div className="flex flex-col min-h-full">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
          <nav aria-label="Breadcrumb" className="py-3">
            <ol className="flex items-center gap-2 text-sm">
              <li>
                <Link
                  href="/reports"
                  className="inline-flex items-center text-gray-500 hover:text-indigo-600 transition-colors"
                >
                  <ArrowLeft className="h-4 w-4 mr-1" />
                  Back to Reports
                </Link>
              </li>
            </ol>
          </nav>
          <div className="py-4">
            <h1 className="text-2xl font-bold text-gray-900">Financial Report</h1>
            <p className="mt-1 text-sm text-gray-500">Analyze income, expenses, and cash flow</p>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 py-6">
        <div className="px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
          {/* Filters */}
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <DateRangePicker
          value={dateRange}
          onChange={setDateRange}
        />
        <Button variant="outline" size="sm" onClick={fetchReport} disabled={loading}>
          <RefreshCw className={cn('h-4 w-4 mr-1', loading && 'animate-spin')} />
          Refresh
        </Button>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-6">
        <ReportCard
          title="Total Income"
          value={report ? formatReportCurrency(report.summary.total_income) : '-'}
          changeType="positive"
          icon={TrendingUp}
          iconBgColor="bg-green-100"
          iconColor="text-green-600"
          loading={loading}
        />
        <ReportCard
          title="Total Expenses"
          value={report ? formatReportCurrency(report.summary.total_expenses) : '-'}
          changeType="negative"
          icon={TrendingDown}
          iconBgColor="bg-red-100"
          iconColor="text-red-600"
          loading={loading}
        />
        <ReportCard
          title="Net Profit"
          value={report ? formatReportCurrency(report.summary.net_profit) : '-'}
          change={report ? formatPercentage(report.summary.profit_margin) + ' margin' : ''}
          changeType={report && report.summary.net_profit > 0 ? 'positive' : 'negative'}
          icon={DollarSign}
          iconBgColor="bg-purple-100"
          iconColor="text-purple-600"
          loading={loading}
        />
        <ReportCard
          title="Cash Balance"
          value={report ? formatReportCurrency(report.cash_flow.closing_balance) : '-'}
          changeType="neutral"
          icon={Wallet}
          iconBgColor="bg-blue-100"
          iconColor="text-blue-600"
          loading={loading}
        />
      </div>

      {/* Income vs Expenses Chart */}
      <div className={cn('mb-6', viewMode === 'expenses' && 'hidden')}>
        <ChartContainer
          title="Income vs Expenses"
          description="Daily comparison of income and expenses"
          loading={loading}
          isEmpty={!report || report.income_expense_trend.length === 0}
          height={350}
          actions={<ExportButtons onExport={handleExport} formats={['pdf', 'csv']} />}
        >
          <LineChartWrapper
            data={trendChartData}
            xKey="date"
            lines={[
              { dataKey: 'income', name: 'Income', color: CHART_COLORS.income },
              { dataKey: 'expense', name: 'Expenses', color: CHART_COLORS.expense },
            ]}
            height={350}
          />
        </ChartContainer>
      </div>

      {/* Cash Flow and Expense Breakdown */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 mb-6">
        {/* Cash Flow Statement */}
        <div className={cn(viewMode === 'expenses' && 'hidden')}>
          <Card>
            <CardHeader>
              <CardTitle>Cash Flow Statement</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="animate-pulse space-y-4">
                  {[1, 2, 3, 4, 5, 6].map((i) => (
                    <div key={i} className="h-8 bg-gray-100 rounded" />
                  ))}
                </div>
              ) : !report ? null : (
                <div className="space-y-3">
                  {/* Opening Balance */}
                  <div className="flex justify-between items-center py-2 border-b">
                    <span className="text-gray-600">Opening Balance</span>
                    <span className="font-medium">{formatReportCurrency(report.cash_flow.opening_balance)}</span>
                  </div>

                  {/* Cash Inflows */}
                  <div className="space-y-2">
                    <p className="text-sm font-medium text-gray-500 uppercase tracking-wide">Cash Inflows</p>
                    <div className="flex justify-between items-center py-1.5 pl-4">
                      <span className="flex items-center gap-2 text-gray-600">
                        <ArrowUpRight className="h-4 w-4 text-green-600" />
                        Cash from Sales
                      </span>
                      <span className="text-green-600 font-medium">
                        +{formatReportCurrency(report.cash_flow.cash_from_sales)}
                      </span>
                    </div>
                    <div className="flex justify-between items-center py-1.5 pl-4">
                      <span className="flex items-center gap-2 text-gray-600">
                        <ArrowUpRight className="h-4 w-4 text-green-600" />
                        Other Income
                      </span>
                      <span className="text-green-600 font-medium">
                        +{formatReportCurrency(report.cash_flow.cash_from_other)}
                      </span>
                    </div>
                  </div>

                  {/* Cash Outflows */}
                  <div className="space-y-2">
                    <p className="text-sm font-medium text-gray-500 uppercase tracking-wide">Cash Outflows</p>
                    <div className="flex justify-between items-center py-1.5 pl-4">
                      <span className="flex items-center gap-2 text-gray-600">
                        <ArrowDownRight className="h-4 w-4 text-red-600" />
                        Payments to Suppliers
                      </span>
                      <span className="text-red-600 font-medium">
                        -{formatReportCurrency(report.cash_flow.cash_to_suppliers)}
                      </span>
                    </div>
                    <div className="flex justify-between items-center py-1.5 pl-4">
                      <span className="flex items-center gap-2 text-gray-600">
                        <ArrowDownRight className="h-4 w-4 text-red-600" />
                        Operating Expenses
                      </span>
                      <span className="text-red-600 font-medium">
                        -{formatReportCurrency(report.cash_flow.operating_expenses)}
                      </span>
                    </div>
                  </div>

                  {/* Net Cash Flow */}
                  <div className="flex justify-between items-center py-2 border-t border-dashed">
                    <span className="text-gray-600 font-medium">Net Cash Flow</span>
                    <span className={cn(
                      'font-bold',
                      report.cash_flow.net_cash_flow >= 0 ? 'text-green-600' : 'text-red-600'
                    )}>
                      {report.cash_flow.net_cash_flow >= 0 ? '+' : ''}
                      {formatReportCurrency(report.cash_flow.net_cash_flow)}
                    </span>
                  </div>

                  {/* Closing Balance */}
                  <div className="flex justify-between items-center py-3 bg-indigo-50 rounded-lg px-3 -mx-3">
                    <span className="font-semibold text-indigo-900">Closing Balance</span>
                    <span className="font-bold text-indigo-600">
                      {formatReportCurrency(report.cash_flow.closing_balance)}
                    </span>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Expense Breakdown */}
        <div>
          <ChartContainer
            title="Expense Breakdown"
            description="Expenses by category"
            loading={loading}
            isEmpty={!report || report.expense_breakdown.length === 0}
            height={300}
            actions={<ExportButtons onExport={handleExport} formats={['csv']} variant="dropdown" />}
          >
            <PieChartWrapper
              data={expenseBreakdownData}
              height={300}
              innerRadius={60}
              outerRadius={100}
            />
          </ChartContainer>
        </div>
      </div>

      {/* Expense Details Table */}
      <div className={cn(viewMode === 'cashflow' && 'hidden')}>
        <Card>
          <CardHeader>
            <CardTitle>Expense Categories Detail</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="animate-pulse space-y-4">
                {[1, 2, 3, 4, 5, 6].map((i) => (
                  <div key={i} className="h-10 bg-gray-100 rounded" />
                ))}
              </div>
            ) : !report || report.expense_breakdown.length === 0 ? (
              <EmptyState
                icon={CreditCard}
                title="No expenses"
                description="No expense data available for this period"
              />
            ) : (
              <div className="space-y-3">
                {report.expense_breakdown.map((item, index) => (
                  <div
                    key={item.category}
                    className="flex items-center justify-between p-4 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <div
                        className="w-4 h-4 rounded-full"
                        style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }}
                      />
                      <div>
                        <p className="font-medium text-gray-900">{item.category}</p>
                        <p className="text-sm text-gray-500">
                          {item.transaction_count} transactions
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-medium text-gray-900">
                        {formatReportCurrency(item.amount)}
                      </p>
                      <p className="text-sm text-gray-500">
                        {item.percentage.toFixed(1)}% of total
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Report Footer */}
      {report && (
        <div className="mt-4 text-sm text-gray-500 text-right">
          Report generated: {new Date(report.generated_at).toLocaleString()}
        </div>
      )}
        </div>
      </main>
    </div>
  );
}
