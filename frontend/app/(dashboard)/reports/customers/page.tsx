/**
 * Customer Report Page
 *
 * Comprehensive customer analytics with top customers by purchase volume,
 * credit status summary, acquisition trends, and retention metrics.
 *
 * WHY: Provides insights into customer behavior and credit risk
 * to help business owners make informed decisions about credit and marketing.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import {
  Users,
  DollarSign,
  TrendingUp,
  AlertCircle,
  ArrowLeft,
  RefreshCw,
  Star,
  Clock,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { EmptyState } from '@/components/dashboard/page-wrapper';
import {
  DateRangePicker,
  ReportCard,
  ChartContainer,
  LineChartWrapper,
  BarChartWrapper,
  ExportButtons,
  PIE_COLORS,
} from '@/components/reports';
import type {
  DateRangeFilter,
  CustomerReport,
  CustomerAcquisitionPoint,
  ExportFormat,
  TopCustomer,
} from '@/lib/types/reports';
import { getDateRangeFromPreset, formatReportCurrency, formatPercentage } from '@/lib/types/reports';
import { cn } from '@/lib/utils';

/**
 * Mock data for customer report (would come from API in production)
 */
const generateMockCustomerReport = (dateRange: DateRangeFilter): CustomerReport => {
  // Generate acquisition trend data
  const acquisitionTrend: CustomerAcquisitionPoint[] = [];
  const startDate = new Date(dateRange.start_date);
  const endDate = new Date(dateRange.end_date);
  const daysDiff = Math.ceil((endDate.getTime() - startDate.getTime()) / (1000 * 60 * 60 * 24));
  let totalCustomers = 145;

  for (let i = 0; i <= Math.min(daysDiff, 30); i++) {
    const date = new Date(startDate);
    date.setDate(date.getDate() + i);
    const newCustomers = Math.floor(Math.random() * 5) + 0;
    totalCustomers += newCustomers;
    acquisitionTrend.push({
      date: date.toISOString().split('T')[0],
      new_customers: newCustomers,
      total_customers: totalCustomers,
      label: date.toLocaleDateString('en-US', { weekday: 'short', day: 'numeric' }),
    });
  }

  const topCustomers: TopCustomer[] = [
    { customer_id: 1, customer_name: 'John Kamau', email: 'john.k@email.com', phone: '+254712345678', total_purchases: 245000, transaction_count: 34, average_purchase: 7206, credit_balance: 15000, last_purchase: new Date(Date.now() - 86400000).toISOString() },
    { customer_id: 2, customer_name: 'Mary Wanjiku', email: 'mary.w@email.com', phone: '+254723456789', total_purchases: 198500, transaction_count: 28, average_purchase: 7089, credit_balance: 0, last_purchase: new Date(Date.now() - 172800000).toISOString() },
    { customer_id: 3, customer_name: 'Peter Ochieng', email: 'peter.o@email.com', phone: '+254734567890', total_purchases: 167800, transaction_count: 23, average_purchase: 7296, credit_balance: 8500, last_purchase: new Date(Date.now() - 259200000).toISOString() },
    { customer_id: 4, customer_name: 'Grace Njeri', email: 'grace.n@email.com', phone: '+254745678901', total_purchases: 145600, transaction_count: 19, average_purchase: 7663, credit_balance: 22000, last_purchase: new Date(Date.now() - 345600000).toISOString() },
    { customer_id: 5, customer_name: 'James Mwangi', email: 'james.m@email.com', phone: '+254756789012', total_purchases: 134200, transaction_count: 17, average_purchase: 7894, credit_balance: 0, last_purchase: new Date(Date.now() - 432000000).toISOString() },
    { customer_id: 6, customer_name: 'Faith Mutua', email: 'faith.m@email.com', phone: '+254767890123', total_purchases: 112300, transaction_count: 15, average_purchase: 7487, credit_balance: 5000, last_purchase: new Date(Date.now() - 518400000).toISOString() },
    { customer_id: 7, customer_name: 'David Kipchoge', email: 'david.k@email.com', phone: '+254778901234', total_purchases: 98500, transaction_count: 12, average_purchase: 8208, credit_balance: 0, last_purchase: new Date(Date.now() - 604800000).toISOString() },
    { customer_id: 8, customer_name: 'Ruth Nyambura', email: 'ruth.n@email.com', phone: '+254789012345', total_purchases: 87200, transaction_count: 11, average_purchase: 7927, credit_balance: 3000, last_purchase: new Date(Date.now() - 691200000).toISOString() },
  ];

  return {
    date_range: dateRange,
    top_customers: topCustomers,
    credit_summary: {
      customers_with_credit: 24,
      total_outstanding: 53500,
      good_standing: 41000,
      overdue: 12500,
      average_credit: 2229,
    },
    acquisition_trend: acquisitionTrend,
    retention_metrics: {
      repeat_rate: 68.5,
      average_lifetime_value: 42500,
      average_frequency: 2.3,
      churn_rate: 8.2,
    },
    generated_at: new Date().toISOString(),
  };
};

/**
 * Format last purchase date to relative time
 */
const formatLastPurchase = (dateString: string | undefined): string => {
  if (!dateString) return 'Never';
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return 'Today';
  if (diffDays === 1) return 'Yesterday';
  if (diffDays < 7) return `${diffDays} days ago`;
  if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`;
  return `${Math.floor(diffDays / 30)} months ago`;
};

/**
 * Customer Report Page Component
 */
export default function CustomerReportPage() {
  const searchParams = useSearchParams();
  const viewMode = searchParams.get('view') || 'all';

  const [dateRange, setDateRange] = React.useState<DateRangeFilter>(
    getDateRangeFromPreset('last_30_days')
  );
  const [report, setReport] = React.useState<CustomerReport | null>(null);
  const [loading, setLoading] = React.useState(true);

  // Fetch report data
  const fetchReport = React.useCallback(async () => {
    setLoading(true);
    try {
      // In production: const response = await reportsAPI.getCustomerReport({ date_range: dateRange });
      await new Promise((resolve) => setTimeout(resolve, 500)); // Simulate API delay
      const mockData = generateMockCustomerReport(dateRange);
      setReport(mockData);
    } catch (error) {
      console.error('Failed to fetch customer report:', error);
    } finally {
      setLoading(false);
    }
  }, [dateRange]);

  React.useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  // Handle export
  const handleExport = async (format: ExportFormat) => {
    console.log(`Exporting customer report as ${format}`);
    alert(`Export to ${format.toUpperCase()} would be triggered here`);
  };

  // Prepare chart data
  const acquisitionChartData = React.useMemo(() => {
    if (!report) return [];
    return report.acquisition_trend.map((point) => ({
      date: point.label || point.date,
      new_customers: point.new_customers,
      total_customers: point.total_customers,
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
            <h1 className="text-2xl font-bold text-gray-900">Customer Report</h1>
            <p className="mt-1 text-sm text-gray-500">Analyze customer behavior, credit status, and acquisition trends</p>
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
          title="Total Customers"
          value={report?.acquisition_trend[report.acquisition_trend.length - 1]?.total_customers ?? '-'}
          subtitle={report ? `${report.acquisition_trend.reduce((sum, p) => sum + p.new_customers, 0)} new this period` : ''}
          icon={Users}
          iconBgColor="bg-blue-100"
          iconColor="text-blue-600"
          loading={loading}
        />
        <ReportCard
          title="Total Revenue"
          value={report ? formatReportCurrency(report.top_customers.reduce((sum, c) => sum + c.total_purchases, 0)) : '-'}
          icon={DollarSign}
          iconBgColor="bg-green-100"
          iconColor="text-green-600"
          loading={loading}
        />
        <ReportCard
          title="Outstanding Credit"
          value={report ? formatReportCurrency(report.credit_summary.total_outstanding) : '-'}
          subtitle={report ? `${report.credit_summary.customers_with_credit} customers` : ''}
          changeType="negative"
          icon={AlertCircle}
          iconBgColor="bg-orange-100"
          iconColor="text-orange-600"
          loading={loading}
        />
        <ReportCard
          title="Repeat Rate"
          value={report ? formatPercentage(report.retention_metrics.repeat_rate) : '-'}
          change={report ? `Churn: ${formatPercentage(report.retention_metrics.churn_rate)}` : ''}
          changeType="positive"
          icon={TrendingUp}
          iconBgColor="bg-purple-100"
          iconColor="text-purple-600"
          loading={loading}
        />
      </div>

      {/* Customer Acquisition Chart */}
      <div className={cn('mb-6', viewMode === 'credit' && 'hidden')}>
        <ChartContainer
          title="Customer Acquisition Trend"
          description="New customers and total customer base over time"
          loading={loading}
          isEmpty={!report || report.acquisition_trend.length === 0}
          height={300}
          actions={<ExportButtons onExport={handleExport} formats={['pdf', 'csv']} />}
        >
          <BarChartWrapper
            data={acquisitionChartData}
            xKey="date"
            bars={[
              { dataKey: 'new_customers', name: 'New Customers', color: PIE_COLORS[0] },
            ]}
            height={300}
          />
        </ChartContainer>
      </div>

      {/* Credit Status and Retention Metrics */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 mb-6">
        {/* Credit Status Summary */}
        <div className={cn(viewMode === 'acquisition' && 'hidden')}>
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Credit Status Summary</CardTitle>
              <ExportButtons onExport={handleExport} formats={['csv']} variant="dropdown" />
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="animate-pulse space-y-4">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <div key={i} className="h-10 bg-gray-100 rounded" />
                  ))}
                </div>
              ) : !report ? null : (
                <div className="space-y-4">
                  {/* Total Outstanding */}
                  <div className="p-4 rounded-lg bg-orange-50 border border-orange-100">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm text-orange-600 font-medium">Total Outstanding Credit</p>
                        <p className="text-2xl font-bold text-orange-700">
                          {formatReportCurrency(report.credit_summary.total_outstanding)}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm text-orange-600">
                          {report.credit_summary.customers_with_credit} customers
                        </p>
                        <p className="text-xs text-orange-500">
                          Avg: {formatReportCurrency(report.credit_summary.average_credit)}
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* Good Standing */}
                  <div className="flex items-center justify-between p-3 rounded-lg bg-green-50 border border-green-100">
                    <div className="flex items-center gap-3">
                      <div className="h-3 w-3 rounded-full bg-green-500" />
                      <div>
                        <p className="font-medium text-gray-900">Good Standing</p>
                        <p className="text-sm text-gray-500">No overdue payments</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-green-600">
                        {formatReportCurrency(report.credit_summary.good_standing)}
                      </p>
                      <p className="text-xs text-gray-500">
                        {((report.credit_summary.good_standing / report.credit_summary.total_outstanding) * 100).toFixed(1)}%
                      </p>
                    </div>
                  </div>

                  {/* Overdue */}
                  <div className="flex items-center justify-between p-3 rounded-lg bg-red-50 border border-red-100">
                    <div className="flex items-center gap-3">
                      <div className="h-3 w-3 rounded-full bg-red-500" />
                      <div>
                        <p className="font-medium text-gray-900">Overdue</p>
                        <p className="text-sm text-gray-500">Past due date</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-red-600">
                        {formatReportCurrency(report.credit_summary.overdue)}
                      </p>
                      <p className="text-xs text-gray-500">
                        {((report.credit_summary.overdue / report.credit_summary.total_outstanding) * 100).toFixed(1)}%
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Retention Metrics */}
        <div className={cn(viewMode === 'credit' && 'hidden')}>
          <Card>
            <CardHeader>
              <CardTitle>Retention Metrics</CardTitle>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="animate-pulse space-y-4">
                  {[1, 2, 3, 4].map((i) => (
                    <div key={i} className="h-16 bg-gray-100 rounded" />
                  ))}
                </div>
              ) : !report ? null : (
                <div className="grid grid-cols-2 gap-4">
                  {/* Repeat Rate */}
                  <div className="p-4 rounded-lg bg-indigo-50 border border-indigo-100">
                    <div className="flex items-center gap-2 mb-2">
                      <TrendingUp className="h-4 w-4 text-indigo-600" />
                      <p className="text-sm text-indigo-600 font-medium">Repeat Rate</p>
                    </div>
                    <p className="text-2xl font-bold text-indigo-700">
                      {formatPercentage(report.retention_metrics.repeat_rate)}
                    </p>
                    <p className="text-xs text-indigo-500 mt-1">
                      Customers with 2+ purchases
                    </p>
                  </div>

                  {/* Lifetime Value */}
                  <div className="p-4 rounded-lg bg-green-50 border border-green-100">
                    <div className="flex items-center gap-2 mb-2">
                      <DollarSign className="h-4 w-4 text-green-600" />
                      <p className="text-sm text-green-600 font-medium">Avg. LTV</p>
                    </div>
                    <p className="text-2xl font-bold text-green-700">
                      {formatReportCurrency(report.retention_metrics.average_lifetime_value)}
                    </p>
                    <p className="text-xs text-green-500 mt-1">
                      Lifetime value
                    </p>
                  </div>

                  {/* Purchase Frequency */}
                  <div className="p-4 rounded-lg bg-purple-50 border border-purple-100">
                    <div className="flex items-center gap-2 mb-2">
                      <Clock className="h-4 w-4 text-purple-600" />
                      <p className="text-sm text-purple-600 font-medium">Frequency</p>
                    </div>
                    <p className="text-2xl font-bold text-purple-700">
                      {report.retention_metrics.average_frequency.toFixed(1)}/mo
                    </p>
                    <p className="text-xs text-purple-500 mt-1">
                      Avg. purchases/month
                    </p>
                  </div>

                  {/* Churn Rate */}
                  <div className="p-4 rounded-lg bg-red-50 border border-red-100">
                    <div className="flex items-center gap-2 mb-2">
                      <AlertCircle className="h-4 w-4 text-red-600" />
                      <p className="text-sm text-red-600 font-medium">Churn Rate</p>
                    </div>
                    <p className="text-2xl font-bold text-red-700">
                      {formatPercentage(report.retention_metrics.churn_rate)}
                    </p>
                    <p className="text-xs text-red-500 mt-1">
                      Inactive customers
                    </p>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Top Customers Table */}
      <div className={cn(viewMode === 'acquisition' && 'hidden')}>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Top Customers by Purchase Volume</CardTitle>
            <ExportButtons onExport={handleExport} formats={['csv']} variant="dropdown" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="animate-pulse space-y-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="h-12 bg-gray-100 rounded" />
                ))}
              </div>
            ) : !report || report.top_customers.length === 0 ? (
              <EmptyState
                icon={Users}
                title="No customer data"
                description="No customer data available for this period"
              />
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Rank</TableHead>
                    <TableHead>Customer</TableHead>
                    <TableHead>Contact</TableHead>
                    <TableHead className="text-right">Total Purchases</TableHead>
                    <TableHead className="text-right">Transactions</TableHead>
                    <TableHead className="text-right">Avg. Purchase</TableHead>
                    <TableHead className="text-right">Credit Balance</TableHead>
                    <TableHead>Last Purchase</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {report.top_customers.map((customer, index) => (
                    <TableRow key={customer.customer_id}>
                      <TableCell>
                        <div className="flex items-center justify-center w-8 h-8 rounded-full bg-indigo-100 text-indigo-600 font-semibold">
                          {index + 1}
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          {index < 3 && (
                            <Star className="h-4 w-4 text-yellow-500 fill-yellow-500" />
                          )}
                          <span className="font-medium">{customer.customer_name}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="text-sm">
                          <p className="text-gray-900">{customer.email}</p>
                          <p className="text-gray-500">{customer.phone}</p>
                        </div>
                      </TableCell>
                      <TableCell className="text-right font-medium text-green-600">
                        {formatReportCurrency(customer.total_purchases)}
                      </TableCell>
                      <TableCell className="text-right">
                        {customer.transaction_count}
                      </TableCell>
                      <TableCell className="text-right text-gray-500">
                        {formatReportCurrency(customer.average_purchase)}
                      </TableCell>
                      <TableCell className="text-right">
                        {customer.credit_balance > 0 ? (
                          <Badge variant="warning">
                            {formatReportCurrency(customer.credit_balance)}
                          </Badge>
                        ) : (
                          <span className="text-gray-400">-</span>
                        )}
                      </TableCell>
                      <TableCell className="text-gray-500 text-sm">
                        {formatLastPurchase(customer.last_purchase)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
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
