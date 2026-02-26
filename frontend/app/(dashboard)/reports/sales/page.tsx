/**
 * Sales Report Page
 *
 * Comprehensive sales analytics with summary statistics, trend charts,
 * payment method breakdown, and top selling products table.
 *
 * WHY: Provides detailed insights into sales performance to help
 * business owners make data-driven decisions.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import {
  DollarSign,
  ShoppingCart,
  TrendingUp,
  Package,
  ArrowLeft,
  RefreshCw,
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
  BarChartWrapper,
  LineChartWrapper,
  PieChartWrapper,
  ExportButtons,
  PIE_COLORS,
} from '@/components/reports';
import type { DateRangeFilter, SalesReport, SalesTrendPoint, ExportFormat } from '@/lib/types/reports';
import { getDateRangeFromPreset, formatReportCurrency } from '@/lib/types/reports';
import { cn } from '@/lib/utils';

/**
 * Mock data for sales report (would come from API in production)
 */
const generateMockSalesReport = (dateRange: DateRangeFilter): SalesReport => {
  // Generate trend data based on group_by
  const trend: SalesTrendPoint[] = [];
  const startDate = new Date(dateRange.start_date);
  const endDate = new Date(dateRange.end_date);
  const daysDiff = Math.ceil((endDate.getTime() - startDate.getTime()) / (1000 * 60 * 60 * 24));

  for (let i = 0; i <= Math.min(daysDiff, 30); i++) {
    const date = new Date(startDate);
    date.setDate(date.getDate() + i);
    const salesAmount = Math.floor(Math.random() * 50000) + 10000;
    trend.push({
      date: date.toISOString().split('T')[0],
      sales: salesAmount,
      transactions: Math.floor(Math.random() * 30) + 5,
      label: date.toLocaleDateString('en-US', { weekday: 'short', day: 'numeric' }),
    });
  }

  return {
    date_range: dateRange,
    summary: {
      total_sales: trend.reduce((sum, t) => sum + t.sales, 0),
      transactions_count: trend.reduce((sum, t) => sum + t.transactions, 0),
      average_sale: 2850,
      items_sold: 892,
      returns_count: 12,
      returns_value: 8500,
      net_sales: trend.reduce((sum, t) => sum + t.sales, 0) - 8500,
    },
    trend,
    by_payment_method: [
      { method: 'Cash', amount: 450000, percentage: 45, count: 234 },
      { method: 'M-Pesa', amount: 380000, percentage: 38, count: 189 },
      { method: 'Card', amount: 120000, percentage: 12, count: 56 },
      { method: 'Credit', amount: 50000, percentage: 5, count: 23 },
    ],
    top_products: [
      { product_id: 1, product_name: 'Rice (5kg)', sku: 'RIC-005', category_name: 'Grains', quantity_sold: 156, revenue: 46800, average_price: 300 },
      { product_id: 2, product_name: 'Cooking Oil (2L)', sku: 'OIL-002', category_name: 'Oils', quantity_sold: 124, revenue: 37200, average_price: 300 },
      { product_id: 3, product_name: 'Sugar (2kg)', sku: 'SUG-002', category_name: 'Sugar', quantity_sold: 98, revenue: 19600, average_price: 200 },
      { product_id: 4, product_name: 'Milk (1L)', sku: 'MLK-001', category_name: 'Dairy', quantity_sold: 87, revenue: 10440, average_price: 120 },
      { product_id: 5, product_name: 'Bread', sku: 'BRD-001', category_name: 'Bakery', quantity_sold: 76, revenue: 7600, average_price: 100 },
      { product_id: 6, product_name: 'Soap (Pack)', sku: 'SOP-001', category_name: 'Household', quantity_sold: 65, revenue: 6500, average_price: 100 },
      { product_id: 7, product_name: 'Flour (2kg)', sku: 'FLR-002', category_name: 'Grains', quantity_sold: 54, revenue: 5400, average_price: 100 },
      { product_id: 8, product_name: 'Tea (250g)', sku: 'TEA-250', category_name: 'Beverages', quantity_sold: 48, revenue: 5760, average_price: 120 },
    ],
    generated_at: new Date().toISOString(),
  };
};

/**
 * Sales Report Page Component
 */
export default function SalesReportPage() {
  const searchParams = useSearchParams();
  const viewMode = searchParams.get('view') || 'all';

  const [dateRange, setDateRange] = React.useState<DateRangeFilter>(
    getDateRangeFromPreset('last_7_days')
  );
  const [groupBy, setGroupBy] = React.useState<'daily' | 'weekly' | 'monthly'>('daily');
  const [report, setReport] = React.useState<SalesReport | null>(null);
  const [loading, setLoading] = React.useState(true);

  // Fetch report data
  const fetchReport = React.useCallback(async () => {
    setLoading(true);
    try {
      // In production: const response = await reportsAPI.getSalesReport({ date_range: dateRange, group_by: groupBy });
      await new Promise((resolve) => setTimeout(resolve, 500)); // Simulate API delay
      const mockData = generateMockSalesReport(dateRange);
      setReport(mockData);
    } catch (error) {
      console.error('Failed to fetch sales report:', error);
    } finally {
      setLoading(false);
    }
  }, [dateRange, groupBy]);

  React.useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  // Handle export
  const handleExport = async (format: ExportFormat) => {
    // In production: const blob = await reportsAPI.exportSalesReport(format, { date_range: dateRange });
    console.log(`Exporting sales report as ${format}`);
    alert(`Export to ${format.toUpperCase()} would be triggered here`);
  };

  // Prepare chart data
  const trendChartData = React.useMemo(() => {
    if (!report) return [];
    return report.trend.map((point) => ({
      date: point.label || point.date,
      sales: point.sales,
      transactions: point.transactions,
    }));
  }, [report]);

  const paymentMethodData = React.useMemo(() => {
    if (!report) return [];
    return report.by_payment_method.map((method) => ({
      name: method.method,
      value: method.amount,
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
            <h1 className="text-2xl font-bold text-gray-900">Sales Report</h1>
            <p className="mt-1 text-sm text-gray-500">Analyze sales performance, trends, and top products</p>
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
        <div className="flex items-center gap-2">
          <div className="flex rounded-lg border border-gray-200 overflow-hidden">
            {(['daily', 'weekly', 'monthly'] as const).map((g) => (
              <button
                key={g}
                onClick={() => setGroupBy(g)}
                className={cn(
                  'px-3 py-1.5 text-sm font-medium transition-colors',
                  groupBy === g
                    ? 'bg-indigo-600 text-white'
                    : 'bg-white text-gray-600 hover:bg-gray-50'
                )}
              >
                {g.charAt(0).toUpperCase() + g.slice(1)}
              </button>
            ))}
          </div>
          <Button variant="outline" size="sm" onClick={fetchReport} disabled={loading}>
            <RefreshCw className={cn('h-4 w-4 mr-1', loading && 'animate-spin')} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-6">
        <ReportCard
          title="Total Sales"
          value={report ? formatReportCurrency(report.summary.total_sales) : '-'}
          change="+15.3% vs last period"
          changeType="positive"
          icon={DollarSign}
          iconBgColor="bg-green-100"
          iconColor="text-green-600"
          loading={loading}
        />
        <ReportCard
          title="Transactions"
          value={report?.summary.transactions_count ?? '-'}
          subtitle={report ? `${report.summary.items_sold} items sold` : ''}
          icon={ShoppingCart}
          iconBgColor="bg-blue-100"
          iconColor="text-blue-600"
          loading={loading}
        />
        <ReportCard
          title="Average Sale"
          value={report ? formatReportCurrency(report.summary.average_sale) : '-'}
          icon={TrendingUp}
          iconBgColor="bg-purple-100"
          iconColor="text-purple-600"
          loading={loading}
        />
        <ReportCard
          title="Returns"
          value={report ? formatReportCurrency(report.summary.returns_value) : '-'}
          subtitle={report ? `${report.summary.returns_count} returns` : ''}
          icon={Package}
          iconBgColor="bg-red-100"
          iconColor="text-red-600"
          loading={loading}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3 mb-6">
        {/* Sales Trend Chart */}
        <div className={cn('lg:col-span-2', viewMode === 'products' && 'hidden')}>
          <ChartContainer
            title="Sales Trend"
            description="Daily sales performance"
            loading={loading}
            isEmpty={!report || report.trend.length === 0}
            height={300}
            actions={
              <ExportButtons onExport={handleExport} formats={['pdf', 'csv']} />
            }
          >
            <BarChartWrapper
              data={trendChartData}
              xKey="date"
              bars={[
                { dataKey: 'sales', name: 'Sales (KES)', color: PIE_COLORS[0] },
              ]}
              height={300}
            />
          </ChartContainer>
        </div>

        {/* Payment Methods Pie Chart */}
        <div className={cn(viewMode === 'products' && 'hidden')}>
          <ChartContainer
            title="Sales by Payment Method"
            loading={loading}
            isEmpty={!report || report.by_payment_method.length === 0}
            height={300}
          >
            <PieChartWrapper
              data={paymentMethodData}
              height={300}
              innerRadius={50}
              outerRadius={90}
            />
          </ChartContainer>
        </div>
      </div>

      {/* Top Products Table */}
      <div className={cn(viewMode === 'trends' && 'hidden')}>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Top Selling Products</CardTitle>
            <ExportButtons onExport={handleExport} formats={['csv']} variant="dropdown" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="animate-pulse space-y-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="h-12 bg-gray-100 rounded" />
                ))}
              </div>
            ) : !report || report.top_products.length === 0 ? (
              <EmptyState
                icon={Package}
                title="No products data"
                description="No sales data available for this period"
              />
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Product</TableHead>
                    <TableHead>SKU</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead className="text-right">Qty Sold</TableHead>
                    <TableHead className="text-right">Revenue</TableHead>
                    <TableHead className="text-right">Avg Price</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {report.top_products.map((product, index) => (
                    <TableRow key={product.product_id}>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <span className="flex items-center justify-center w-6 h-6 rounded-full bg-gray-100 text-xs font-medium">
                            {index + 1}
                          </span>
                          {product.product_name}
                        </div>
                      </TableCell>
                      <TableCell className="text-gray-500 font-mono text-sm">
                        {product.sku}
                      </TableCell>
                      <TableCell>
                        <Badge variant="secondary">{product.category_name}</Badge>
                      </TableCell>
                      <TableCell className="text-right font-medium">
                        {product.quantity_sold}
                      </TableCell>
                      <TableCell className="text-right font-medium text-green-600">
                        {formatReportCurrency(product.revenue)}
                      </TableCell>
                      <TableCell className="text-right text-gray-500">
                        {formatReportCurrency(product.average_price)}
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
