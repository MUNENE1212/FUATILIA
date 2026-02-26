/**
 * Inventory Dashboard Page
 *
 * Main inventory overview page with summary cards, recent stock movements,
 * low stock alerts, and quick actions.
 *
 * WHY: Provides a comprehensive view of inventory status at a glance,
 * enabling quick decision-making and inventory management.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import { inventoryAPI } from '@/lib/api-client';
import type {
  InventorySummary,
  StockMovement,
} from '@/lib/types/inventory';
import {
  STOCK_MOVEMENT_REASON_LABELS,
} from '@/lib/types/inventory';
import { formatCurrency } from '@/lib/types/sales';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { LowStockAlert } from '@/components/inventory/low-stock-alert';
import {
  Package,
  AlertTriangle,
  XCircle,
  DollarSign,
  Plus,
  ArrowUpDown,
  List,
  Tag,
  TrendingUp,
  TrendingDown,
  Clock,
  ChevronRight,
} from 'lucide-react';
import { cn } from '@/lib/utils';

/**
 * Stat card component for inventory metrics
 */
interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ComponentType<{ className?: string }>;
  iconColor: string;
  iconBg: string;
  trend?: {
    value: number;
    isPositive: boolean;
  };
  href?: string;
}

function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  iconColor,
  iconBg,
  trend,
  href,
}: StatCardProps) {
  const content = (
    <Card className={cn('transition-shadow hover:shadow-md', href && 'cursor-pointer')}>
      <CardContent className="pt-6">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <p className="text-sm font-medium text-gray-500">{title}</p>
            <p className="mt-2 text-3xl font-bold text-gray-900">{value}</p>
            {subtitle && (
              <p className="mt-1 text-sm text-gray-500">{subtitle}</p>
            )}
            {trend && (
              <div className="mt-2 flex items-center gap-1">
                {trend.isPositive ? (
                  <TrendingUp className="h-4 w-4 text-green-500" />
                ) : (
                  <TrendingDown className="h-4 w-4 text-red-500" />
                )}
                <span
                  className={cn(
                    'text-sm font-medium',
                    trend.isPositive ? 'text-green-600' : 'text-red-600'
                  )}
                >
                  {trend.isPositive ? '+' : ''}{trend.value}%
                </span>
                <span className="text-sm text-gray-500">vs last month</span>
              </div>
            )}
          </div>
          <div className={cn('rounded-full p-3', iconBg)}>
            <Icon className={cn('h-6 w-6', iconColor)} />
          </div>
        </div>
      </CardContent>
    </Card>
  );

  if (href) {
    return <Link href={href}>{content}</Link>;
  }

  return content;
}

/**
 * Quick action button component
 */
interface QuickActionProps {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  description: string;
  href: string;
  color?: string;
}

function QuickAction({
  icon: Icon,
  label,
  description,
  href,
  color = 'indigo',
}: QuickActionProps) {
  return (
    <Link href={href}>
      <Button
        variant="outline"
        className="w-full justify-start h-auto py-4 px-4"
      >
        <div className={cn('rounded-lg p-2 mr-3', `bg-${color}-100`)}>
          <Icon className={cn('h-5 w-5', `text-${color}-600`)} />
        </div>
        <div className="text-left">
          <p className="font-medium text-gray-900">{label}</p>
          <p className="text-xs text-gray-500">{description}</p>
        </div>
      </Button>
    </Link>
  );
}

/**
 * Stock movement item component
 */
interface StockMovementItemProps {
  movement: StockMovement;
}

function StockMovementItem({ movement }: StockMovementItemProps) {
  const isIncoming = movement.quantity > 0;

  return (
    <div className="flex items-center gap-3 py-3 border-b border-gray-100 last:border-0">
      <div
        className={cn(
          'rounded-full p-2',
          isIncoming ? 'bg-green-100' : 'bg-red-100'
        )}
      >
        {isIncoming ? (
          <TrendingUp className="h-4 w-4 text-green-600" />
        ) : (
          <TrendingDown className="h-4 w-4 text-red-600" />
        )}
      </div>
      <div className="flex-1 min-w-0">
        <p className="font-medium text-gray-900 truncate">
          {movement.product_name || `Product #${movement.product_id}`}
        </p>
        <p className="text-sm text-gray-500">
          {STOCK_MOVEMENT_REASON_LABELS[movement.reason]}
        </p>
      </div>
      <div className="text-right">
        <p
          className={cn(
            'font-medium',
            isIncoming ? 'text-green-600' : 'text-red-600'
          )}
        >
          {isIncoming ? '+' : ''}{movement.quantity}
        </p>
        <p className="text-xs text-gray-400">
          {new Date(movement.created_at).toLocaleDateString()}
        </p>
      </div>
    </div>
  );
}

export default function InventoryDashboardPage() {
  // Fetch inventory summary
  const { data: summaryData } = useQuery({
    queryKey: ['inventory-summary'],
    queryFn: () => inventoryAPI.getSummary(),
  });

  // Fetch recent stock movements
  const { data: movementsData, isLoading: movementsLoading } = useQuery({
    queryKey: ['recent-stock-movements'],
    queryFn: () => inventoryAPI.getRecentMovements({ per_page: 5 }),
  });

  // Fetch low stock products (handled by LowStockAlert component)
  // This query is used by the LowStockAlert component

  const summary: InventorySummary = summaryData?.data || {
    total_products: 0,
    active_products: 0,
    low_stock_count: 0,
    out_of_stock_count: 0,
    total_value: 0,
    total_retail_value: 0,
  };

  const movements: StockMovement[] = movementsData?.data || [];
  // Low stock products are handled by LowStockAlert component

  return (
    <PageWrapper
      title="Inventory"
      description="Manage your products, stock, and categories"
      actions={
        <Link href="/inventory/products">
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Add Product
          </Button>
        </Link>
      }
    >
      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title="Total Products"
          value={summary.total_products}
          subtitle={`${summary.active_products} active`}
          icon={Package}
          iconColor="text-indigo-600"
          iconBg="bg-indigo-100"
          href="/inventory/products"
        />
        <StatCard
          title="Low Stock"
          value={summary.low_stock_count}
          subtitle="Items below threshold"
          icon={AlertTriangle}
          iconColor="text-yellow-600"
          iconBg="bg-yellow-100"
          href="/inventory/products?stock_status=low_stock"
        />
        <StatCard
          title="Out of Stock"
          value={summary.out_of_stock_count}
          subtitle="Need immediate restock"
          icon={XCircle}
          iconColor="text-red-600"
          iconBg="bg-red-100"
          href="/inventory/products?stock_status=out_of_stock"
        />
        <StatCard
          title="Inventory Value"
          value={formatCurrency(summary.total_value)}
          subtitle={`Retail: ${formatCurrency(summary.total_retail_value)}`}
          icon={DollarSign}
          iconColor="text-green-600"
          iconBg="bg-green-100"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Quick Actions & Low Stock */}
        <div className="lg:col-span-1 space-y-6">
          {/* Quick Actions */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Quick Actions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <QuickAction
                icon={Plus}
                label="Add Product"
                description="Create a new product"
                href="/inventory/products"
              />
              <QuickAction
                icon={ArrowUpDown}
                label="Adjust Stock"
                description="Update stock quantities"
                href="/inventory/products"
                color="green"
              />
              <QuickAction
                icon={List}
                label="View All Products"
                description="Browse product catalog"
                href="/inventory/products"
                color="blue"
              />
              <QuickAction
                icon={Tag}
                label="Manage Categories"
                description="Organize products"
                href="/inventory/categories"
                color="purple"
              />
            </CardContent>
          </Card>

          {/* Low Stock Alert */}
          <LowStockAlert limit={5} />
        </div>

        {/* Right Column - Recent Movements */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <div>
                <CardTitle className="text-base">Recent Stock Movements</CardTitle>
                <p className="text-sm text-gray-500 mt-1">
                  Latest inventory changes
                </p>
              </div>
              <Link href="/inventory/movements">
                <Button variant="ghost" size="sm">
                  View All
                  <ChevronRight className="h-4 w-4 ml-1" />
                </Button>
              </Link>
            </CardHeader>
            <CardContent>
              {movementsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <div className="h-6 w-6 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
                </div>
              ) : movements.length === 0 ? (
                <div className="text-center py-8">
                  <Clock className="h-8 w-8 text-gray-400 mx-auto mb-2" />
                  <p className="text-gray-500">No recent stock movements</p>
                  <p className="text-sm text-gray-400">
                    Stock adjustments will appear here
                  </p>
                </div>
              ) : (
                <div className="divide-y divide-gray-100">
                  {movements.map((movement) => (
                    <StockMovementItem
                      key={movement.id}
                      movement={movement}
                    />
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Stock Summary by Category */}
          <Card className="mt-6">
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Inventory Overview</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="text-center p-4 bg-gray-50 rounded-lg">
                  <p className="text-2xl font-bold text-gray-900">
                    {summary.active_products}
                  </p>
                  <p className="text-sm text-gray-500">Active Products</p>
                </div>
                <div className="text-center p-4 bg-green-50 rounded-lg">
                  <p className="text-2xl font-bold text-green-700">
                    {summary.total_products - summary.low_stock_count - summary.out_of_stock_count}
                  </p>
                  <p className="text-sm text-green-600">In Stock</p>
                </div>
                <div className="text-center p-4 bg-yellow-50 rounded-lg">
                  <p className="text-2xl font-bold text-yellow-700">
                    {summary.low_stock_count}
                  </p>
                  <p className="text-sm text-yellow-600">Low Stock</p>
                </div>
                <div className="text-center p-4 bg-red-50 rounded-lg">
                  <p className="text-2xl font-bold text-red-700">
                    {summary.out_of_stock_count}
                  </p>
                  <p className="text-sm text-red-600">Out of Stock</p>
                </div>
              </div>

              {/* Visual Stock Status Bar */}
              {summary.total_products > 0 && (
                <div className="mt-4">
                  <div className="flex h-3 rounded-full overflow-hidden bg-gray-200">
                    <div
                      className="bg-green-500"
                      style={{
                        width: `${((summary.total_products - summary.low_stock_count - summary.out_of_stock_count) / summary.total_products) * 100}%`,
                      }}
                    />
                    <div
                      className="bg-yellow-500"
                      style={{
                        width: `${(summary.low_stock_count / summary.total_products) * 100}%`,
                      }}
                    />
                    <div
                      className="bg-red-500"
                      style={{
                        width: `${(summary.out_of_stock_count / summary.total_products) * 100}%`,
                      }}
                    />
                  </div>
                  <div className="flex justify-between mt-2 text-xs text-gray-500">
                    <span className="flex items-center gap-1">
                      <span className="h-2 w-2 rounded-full bg-green-500" />
                      In Stock
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="h-2 w-2 rounded-full bg-yellow-500" />
                      Low Stock
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="h-2 w-2 rounded-full bg-red-500" />
                      Out of Stock
                    </span>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </PageWrapper>
  );
}
