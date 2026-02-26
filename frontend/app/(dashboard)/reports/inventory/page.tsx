/**
 * Inventory Report Page
 *
 * Comprehensive inventory analytics with stock valuation, low stock alerts,
 * stock movement history, and category breakdown.
 *
 * WHY: Provides visibility into inventory health to prevent stockouts
 * and optimize stock management.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import {
  Package,
  AlertTriangle,
  TrendingDown,
  TrendingUp,
  ArrowLeft,
  RefreshCw,
  ArrowUpRight,
  ArrowDownRight,
  Minus,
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
  PieChartWrapper,
  ExportButtons,
  PIE_COLORS,
} from '@/components/reports';
import type { DateRangeFilter, InventoryReport, LowStockItem, StockMovementRecord, ExportFormat } from '@/lib/types/reports';
import { getDateRangeFromPreset, formatReportCurrency } from '@/lib/types/reports';
import { cn } from '@/lib/utils';

/**
 * Mock data for inventory report (would come from API in production)
 */
const generateMockInventoryReport = (dateRange: DateRangeFilter): InventoryReport => {
  const lowStockItems: LowStockItem[] = [
    { product_id: 1, product_name: 'Rice (5kg)', sku: 'RIC-005', category_name: 'Grains', current_quantity: 5, min_stock: 20, reorder_level: 30, unit_cost: 250, status: 'critical' },
    { product_id: 2, product_name: 'Cooking Oil (2L)', sku: 'OIL-002', category_name: 'Oils', current_quantity: 8, min_stock: 15, reorder_level: 25, unit_cost: 280, status: 'critical' },
    { product_id: 3, product_name: 'Sugar (2kg)', sku: 'SUG-002', category_name: 'Sugar', current_quantity: 12, min_stock: 15, reorder_level: 25, unit_cost: 180, status: 'low' },
    { product_id: 4, product_name: 'Milk (1L)', sku: 'MLK-001', category_name: 'Dairy', current_quantity: 15, min_stock: 20, reorder_level: 30, unit_cost: 100, status: 'low' },
    { product_id: 5, product_name: 'Soap (Pack)', sku: 'SOP-001', category_name: 'Household', current_quantity: 18, min_stock: 25, reorder_level: 40, unit_cost: 85, status: 'low' },
  ];

  const stockMovements: StockMovementRecord[] = [
    { id: 1, product_id: 1, product_name: 'Rice (5kg)', movement_type: 'out', quantity: 10, quantity_before: 15, quantity_after: 5, reason: 'Sale', reference: 'SO-1234', created_at: new Date().toISOString() },
    { id: 2, product_id: 2, product_name: 'Cooking Oil (2L)', movement_type: 'out', quantity: 5, quantity_before: 13, quantity_after: 8, reason: 'Sale', reference: 'SO-1235', created_at: new Date(Date.now() - 3600000).toISOString() },
    { id: 3, product_id: 6, product_name: 'Flour (2kg)', movement_type: 'in', quantity: 50, quantity_before: 20, quantity_after: 70, reason: 'Purchase', reference: 'PO-567', created_at: new Date(Date.now() - 7200000).toISOString() },
    { id: 4, product_id: 3, product_name: 'Sugar (2kg)', movement_type: 'adjustment', quantity: -3, quantity_before: 15, quantity_after: 12, reason: 'Damaged goods', reference: 'ADJ-001', created_at: new Date(Date.now() - 10800000).toISOString() },
    { id: 5, product_id: 7, product_name: 'Tea (250g)', movement_type: 'in', quantity: 30, quantity_before: 10, quantity_after: 40, reason: 'Purchase', reference: 'PO-568', created_at: new Date(Date.now() - 14400000).toISOString() },
  ];

  return {
    date_range: dateRange,
    valuation: {
      total_products: 156,
      total_items: 4250,
      total_value_at_cost: 850000,
      total_value_at_retail: 1200000,
      potential_profit: 350000,
    },
    low_stock_items: lowStockItems,
    stock_movements: stockMovements,
    by_category: [
      { category_id: 1, category_name: 'Grains & Cereals', product_count: 24, total_items: 850, value_at_cost: 180000, percentage: 21.2 },
      { category_id: 2, category_name: 'Oils & Fats', product_count: 12, total_items: 320, value_at_cost: 120000, percentage: 14.1 },
      { category_id: 3, category_name: 'Dairy', product_count: 18, total_items: 560, value_at_cost: 95000, percentage: 11.2 },
      { category_id: 4, category_name: 'Beverages', product_count: 28, total_items: 780, value_at_cost: 140000, percentage: 16.5 },
      { category_id: 5, category_name: 'Household', product_count: 35, total_items: 920, value_at_cost: 115000, percentage: 13.5 },
      { category_id: 6, category_name: 'Snacks', product_count: 22, total_items: 520, value_at_cost: 85000, percentage: 10.0 },
      { category_id: 7, category_name: 'Others', product_count: 17, total_items: 300, value_at_cost: 115000, percentage: 13.5 },
    ],
    generated_at: new Date().toISOString(),
  };
};

/**
 * Get status badge variant and label
 */
const getStockStatus = (status: 'critical' | 'low' | 'normal') => {
  switch (status) {
    case 'critical':
      return { variant: 'error' as const, label: 'Critical' };
    case 'low':
      return { variant: 'warning' as const, label: 'Low' };
    default:
      return { variant: 'default' as const, label: 'Normal' };
  }
};

/**
 * Inventory Report Page Component
 */
export default function InventoryReportPage() {
  const searchParams = useSearchParams();
  const viewMode = searchParams.get('view') || 'all';

  const [dateRange, setDateRange] = React.useState<DateRangeFilter>(
    getDateRangeFromPreset('last_30_days')
  );
  const [report, setReport] = React.useState<InventoryReport | null>(null);
  const [loading, setLoading] = React.useState(true);

  // Fetch report data
  const fetchReport = React.useCallback(async () => {
    setLoading(true);
    try {
      // In production: const response = await reportsAPI.getInventoryReport({ date_range: dateRange });
      await new Promise((resolve) => setTimeout(resolve, 500)); // Simulate API delay
      const mockData = generateMockInventoryReport(dateRange);
      setReport(mockData);
    } catch (error) {
      console.error('Failed to fetch inventory report:', error);
    } finally {
      setLoading(false);
    }
  }, [dateRange]);

  React.useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  // Handle export
  const handleExport = async (format: ExportFormat) => {
    console.log(`Exporting inventory report as ${format}`);
    alert(`Export to ${format.toUpperCase()} would be triggered here`);
  };

  // Prepare chart data
  const categoryChartData = React.useMemo(() => {
    if (!report) return [];
    return report.by_category.map((cat) => ({
      name: cat.category_name,
      value: cat.value_at_cost,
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
            <h1 className="text-2xl font-bold text-gray-900">Inventory Report</h1>
            <p className="mt-1 text-sm text-gray-500">Monitor stock levels, valuation, and movements</p>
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
          title="Total Products"
          value={report?.valuation.total_products ?? '-'}
          subtitle={report ? `${report.valuation.total_items.toLocaleString()} items` : ''}
          icon={Package}
          iconBgColor="bg-blue-100"
          iconColor="text-blue-600"
          loading={loading}
        />
        <ReportCard
          title="Stock Value (Cost)"
          value={report ? formatReportCurrency(report.valuation.total_value_at_cost) : '-'}
          change={report ? `Retail: ${formatReportCurrency(report.valuation.total_value_at_retail)}` : ''}
          changeType="neutral"
          icon={TrendingUp}
          iconBgColor="bg-green-100"
          iconColor="text-green-600"
          loading={loading}
        />
        <ReportCard
          title="Potential Profit"
          value={report ? formatReportCurrency(report.valuation.potential_profit) : '-'}
          changeType="positive"
          icon={TrendingUp}
          iconBgColor="bg-purple-100"
          iconColor="text-purple-600"
          loading={loading}
        />
        <ReportCard
          title="Low Stock Items"
          value={report?.low_stock_items.length ?? '-'}
          changeType="negative"
          icon={AlertTriangle}
          iconBgColor="bg-red-100"
          iconColor="text-red-600"
          loading={loading}
          onClick={() => {
            const element = document.getElementById('low-stock-section');
            element?.scrollIntoView({ behavior: 'smooth' });
          }}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2 mb-6">
        {/* Category Breakdown Chart */}
        <ChartContainer
          title="Stock by Category"
          description="Value distribution across categories"
          loading={loading}
          isEmpty={!report || report.by_category.length === 0}
          height={300}
          actions={<ExportButtons onExport={handleExport} formats={['csv']} variant="dropdown" />}
        >
          <PieChartWrapper
            data={categoryChartData}
            height={300}
            innerRadius={60}
            outerRadius={100}
          />
        </ChartContainer>

        {/* Category Details */}
        <Card>
          <CardHeader>
            <CardTitle>Category Details</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="animate-pulse space-y-3">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="h-10 bg-gray-100 rounded" />
                ))}
              </div>
            ) : !report ? null : (
              <div className="space-y-3">
                {report.by_category.slice(0, 5).map((cat, index) => (
                  <div
                    key={cat.category_id}
                    className="flex items-center justify-between p-3 rounded-lg bg-gray-50"
                  >
                    <div className="flex items-center gap-3">
                      <div
                        className="w-3 h-3 rounded-full"
                        style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }}
                      />
                      <div>
                        <p className="font-medium text-gray-900">{cat.category_name}</p>
                        <p className="text-sm text-gray-500">
                          {cat.product_count} products, {cat.total_items} items
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-medium text-gray-900">
                        {formatReportCurrency(cat.value_at_cost)}
                      </p>
                      <p className="text-sm text-gray-500">{cat.percentage.toFixed(1)}%</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Low Stock Section */}
      <div id="low-stock-section" className={cn('mb-6', viewMode === 'movement' && 'hidden')}>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div className="flex items-center gap-2">
              <CardTitle>Low Stock Alert</CardTitle>
              {report && report.low_stock_items.length > 0 && (
                <Badge variant="error">{report.low_stock_items.length} items</Badge>
              )}
            </div>
            <ExportButtons onExport={handleExport} formats={['csv']} variant="dropdown" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="animate-pulse space-y-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="h-12 bg-gray-100 rounded" />
                ))}
              </div>
            ) : !report || report.low_stock_items.length === 0 ? (
              <EmptyState
                icon={Package}
                title="All items stocked"
                description="No items are below minimum stock level"
              />
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Status</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead>SKU</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead className="text-right">Current</TableHead>
                    <TableHead className="text-right">Min Stock</TableHead>
                    <TableHead className="text-right">Reorder At</TableHead>
                    <TableHead className="text-right">Value</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {report.low_stock_items.map((item) => {
                    const status = getStockStatus(item.status);
                    return (
                      <TableRow key={item.product_id}>
                        <TableCell>
                          <Badge variant={status.variant as 'error' | 'warning' | 'default'}>
                            {status.label}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-medium">{item.product_name}</TableCell>
                        <TableCell className="text-gray-500 font-mono text-sm">
                          {item.sku}
                        </TableCell>
                        <TableCell>
                          <Badge variant="secondary">{item.category_name}</Badge>
                        </TableCell>
                        <TableCell className="text-right font-medium">
                          <span className={cn(
                            item.status === 'critical' && 'text-red-600',
                            item.status === 'low' && 'text-orange-600'
                          )}>
                            {item.current_quantity}
                          </span>
                        </TableCell>
                        <TableCell className="text-right text-gray-500">
                          {item.min_stock}
                        </TableCell>
                        <TableCell className="text-right text-gray-500">
                          {item.reorder_level}
                        </TableCell>
                        <TableCell className="text-right">
                          {formatReportCurrency(item.current_quantity * item.unit_cost)}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Stock Movement History */}
      <div className={cn(viewMode === 'status' && 'hidden')}>
        <Card>
          <CardHeader>
            <CardTitle>Recent Stock Movements</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="animate-pulse space-y-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="h-12 bg-gray-100 rounded" />
                ))}
              </div>
            ) : !report || report.stock_movements.length === 0 ? (
              <EmptyState
                icon={Package}
                title="No movements"
                description="No stock movements recorded in this period"
              />
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Type</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead className="text-right">Change</TableHead>
                    <TableHead className="text-right">Before</TableHead>
                    <TableHead className="text-right">After</TableHead>
                    <TableHead>Reason</TableHead>
                    <TableHead>Reference</TableHead>
                    <TableHead>Date</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {report.stock_movements.map((movement) => (
                    <TableRow key={movement.id}>
                      <TableCell>
                        <div className="flex items-center gap-1">
                          {movement.movement_type === 'in' && (
                            <ArrowUpRight className="h-4 w-4 text-green-600" />
                          )}
                          {movement.movement_type === 'out' && (
                            <ArrowDownRight className="h-4 w-4 text-red-600" />
                          )}
                          {movement.movement_type === 'adjustment' && (
                            <Minus className="h-4 w-4 text-gray-600" />
                          )}
                          <span className={cn(
                            'capitalize font-medium',
                            movement.movement_type === 'in' && 'text-green-600',
                            movement.movement_type === 'out' && 'text-red-600',
                            movement.movement_type === 'adjustment' && 'text-gray-600'
                          )}>
                            {movement.movement_type}
                          </span>
                        </div>
                      </TableCell>
                      <TableCell className="font-medium">{movement.product_name}</TableCell>
                      <TableCell className={cn(
                        'text-right font-medium',
                        movement.quantity > 0 ? 'text-green-600' : 'text-red-600'
                      )}>
                        {movement.quantity > 0 ? '+' : ''}{movement.quantity}
                      </TableCell>
                      <TableCell className="text-right text-gray-500">
                        {movement.quantity_before}
                      </TableCell>
                      <TableCell className="text-right font-medium">
                        {movement.quantity_after}
                      </TableCell>
                      <TableCell className="text-gray-500">{movement.reason}</TableCell>
                      <TableCell className="font-mono text-sm text-gray-500">
                        {movement.reference}
                      </TableCell>
                      <TableCell className="text-gray-500 text-sm">
                        {new Date(movement.created_at).toLocaleString()}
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
