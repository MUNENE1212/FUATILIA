/**
 * Reports Dashboard Page
 *
 * Main reports landing page with category cards for different report types.
 * Provides quick access to sales, inventory, financial, and customer reports.
 *
 * WHY: Centralized access point for all reporting functionality
 * helps users quickly find and generate the reports they need.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import {
  BarChart3,
  DollarSign,
  Package,
  Users,
  TrendingUp,
  FileText,
  Calendar,
  Download,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { PageWrapper, PageHeader, EmptyState } from '@/components/dashboard/page-wrapper';
import { DateRangePicker, ReportCard } from '@/components/reports';
import type { DateRangeFilter } from '@/lib/types/reports';
import { getDateRangeFromPreset } from '@/lib/types/reports';
import { cn } from '@/lib/utils';

/**
 * Report category configuration
 */
interface ReportCategoryConfig {
  id: string;
  name: string;
  description: string;
  icon: React.ElementType;
  href: string;
  color: string;
  bgColor: string;
  subReports: {
    name: string;
    href: string;
    description: string;
  }[];
}

/**
 * Available report categories
 */
const REPORT_CATEGORIES: ReportCategoryConfig[] = [
  {
    id: 'sales',
    name: 'Sales Report',
    description: 'Track sales performance, trends, and top products',
    icon: DollarSign,
    href: '/reports/sales',
    color: 'text-green-600',
    bgColor: 'bg-green-100',
    subReports: [
      { name: 'Daily Sales', href: '/reports/sales?view=daily', description: 'Today\'s sales summary' },
      { name: 'Sales Trends', href: '/reports/sales?view=trends', description: 'Weekly and monthly trends' },
      { name: 'Top Products', href: '/reports/sales?view=products', description: 'Best selling items' },
    ],
  },
  {
    id: 'inventory',
    name: 'Inventory Report',
    description: 'Monitor stock levels, valuation, and movements',
    icon: Package,
    href: '/reports/inventory',
    color: 'text-blue-600',
    bgColor: 'bg-blue-100',
    subReports: [
      { name: 'Stock Status', href: '/reports/inventory?view=status', description: 'Current inventory levels' },
      { name: 'Low Stock Alert', href: '/reports/inventory?view=low-stock', description: 'Items below threshold' },
      { name: 'Stock Movement', href: '/reports/inventory?view=movement', description: 'Recent stock changes' },
    ],
  },
  {
    id: 'financial',
    name: 'Financial Report',
    description: 'Analyze income, expenses, and cash flow',
    icon: TrendingUp,
    href: '/reports/financial',
    color: 'text-purple-600',
    bgColor: 'bg-purple-100',
    subReports: [
      { name: 'Profit & Loss', href: '/reports/financial?view=pnl', description: 'Income vs expenses' },
      { name: 'Cash Flow', href: '/reports/financial?view=cashflow', description: 'Cash movement analysis' },
      { name: 'Expense Breakdown', href: '/reports/financial?view=expenses', description: 'Spending by category' },
    ],
  },
  {
    id: 'customers',
    name: 'Customer Report',
    description: 'Understand customer behavior and credit status',
    icon: Users,
    href: '/reports/customers',
    color: 'text-orange-600',
    bgColor: 'bg-orange-100',
    subReports: [
      { name: 'Top Customers', href: '/reports/customers?view=top', description: 'Highest spenders' },
      { name: 'Credit Status', href: '/reports/customers?view=credit', description: 'Outstanding balances' },
      { name: 'Acquisition', href: '/reports/customers?view=acquisition', description: 'New customer trends' },
    ],
  },
];

/**
 * Quick stats for the dashboard (mock data - would come from API)
 */
interface QuickStats {
  todaySales: number;
  transactionsCount: number;
  lowStockItems: number;
  outstandingCredit: number;
}

/**
 * Reports Dashboard Page Component
 */
export default function ReportsPage() {
  const [dateRange, setDateRange] = React.useState<DateRangeFilter>(
    getDateRangeFromPreset('last_7_days')
  );
  const [quickStats, setQuickStats] = React.useState<QuickStats | null>(null);
  const [loading, setLoading] = React.useState(true);

  // Fetch quick stats on mount
  React.useEffect(() => {
    const fetchQuickStats = async () => {
      try {
        // In production, this would call the API
        // const response = await reportsAPI.getQuickStats(dateRange);
        // setQuickStats(response.data);

        // Mock data for now
        setQuickStats({
          todaySales: 125840,
          transactionsCount: 47,
          lowStockItems: 8,
          outstandingCredit: 45000,
        });
      } catch (error) {
        console.error('Failed to fetch quick stats:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchQuickStats();
  }, [dateRange]);

  return (
    <PageWrapper
      title="Reports & Analytics"
      description="Generate and export comprehensive business reports"
    >

      {/* Date Range Selector */}
      <div className="mb-6">
        <DateRangePicker
          value={dateRange}
          onChange={setDateRange}
        />
      </div>

      {/* Quick Stats */}
      <div className="mb-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Quick Overview</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <ReportCard
            title="Today's Sales"
            value={quickStats ? `KES ${quickStats.todaySales.toLocaleString()}` : '-'}
            change="+12.5%"
            changeType="positive"
            icon={DollarSign}
            iconBgColor="bg-green-100"
            iconColor="text-green-600"
            loading={loading}
          />
          <ReportCard
            title="Transactions"
            value={quickStats?.transactionsCount ?? '-'}
            change="+8"
            changeType="positive"
            icon={BarChart3}
            iconBgColor="bg-blue-100"
            iconColor="text-blue-600"
            loading={loading}
          />
          <ReportCard
            title="Low Stock Items"
            value={quickStats?.lowStockItems ?? '-'}
            changeType="negative"
            icon={Package}
            iconBgColor="bg-red-100"
            iconColor="text-red-600"
            loading={loading}
          />
          <ReportCard
            title="Outstanding Credit"
            value={quickStats ? `KES ${quickStats.outstandingCredit.toLocaleString()}` : '-'}
            icon={Users}
            iconBgColor="bg-orange-100"
            iconColor="text-orange-600"
            loading={loading}
          />
        </div>
      </div>

      {/* Report Categories */}
      <div className="mb-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Report Categories</h2>
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          {REPORT_CATEGORIES.map((category) => (
            <ReportCategoryCard key={category.id} category={category} />
          ))}
        </div>
      </div>

      {/* Recent Reports Section */}
      <div>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <QuickActionCard
            icon={Calendar}
            title="Daily Summary"
            description="View today's business summary"
            href="/reports/sales?view=daily"
          />
          <QuickActionCard
            icon={FileText}
            title="Export All"
            description="Export data to PDF or CSV"
            href="#"
          />
          <QuickActionCard
            icon={TrendingUp}
            title="Performance"
            description="Business performance metrics"
            href="/reports/financial"
          />
          <QuickActionCard
            icon={Download}
            title="Scheduled Reports"
            description="Set up automated reports"
            href="#"
            disabled
          />
        </div>
      </div>
    </PageWrapper>
  );
}

/**
 * Report Category Card Component
 */
interface ReportCategoryCardProps {
  category: ReportCategoryConfig;
}

function ReportCategoryCard({ category }: ReportCategoryCardProps) {
  const Icon = category.icon;

  return (
    <Card className="transition-all hover:shadow-lg">
      <CardHeader className="pb-2">
        <div className="flex items-center gap-3">
          <div className={cn('rounded-lg p-2.5', category.bgColor)}>
            <Icon className={cn('h-6 w-6', category.color)} />
          </div>
          <div>
            <CardTitle className="text-base">{category.name}</CardTitle>
            <p className="text-sm text-gray-500">{category.description}</p>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-2">
          {category.subReports.map((subReport) => (
            <Link
              key={subReport.name}
              href={subReport.href}
              className="flex items-center justify-between rounded-lg p-2 hover:bg-gray-50 transition-colors"
            >
              <div>
                <p className="text-sm font-medium text-gray-700">{subReport.name}</p>
                <p className="text-xs text-gray-500">{subReport.description}</p>
              </div>
              <BarChart3 className="h-4 w-4 text-gray-400" />
            </Link>
          ))}
        </div>
        <div className="mt-4 pt-4 border-t">
          <Link href={category.href}>
            <Button variant="outline" className="w-full">
              View Full Report
            </Button>
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}

/**
 * Quick Action Card Component
 */
interface QuickActionCardProps {
  icon: React.ElementType;
  title: string;
  description: string;
  href: string;
  disabled?: boolean;
}

function QuickActionCard({ icon: Icon, title, description, href, disabled = false }: QuickActionCardProps) {
  if (disabled) {
    return (
      <Card className="opacity-60 cursor-not-allowed">
        <CardContent className="p-4">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-gray-100 p-2.5">
              <Icon className="h-5 w-5 text-gray-400" />
            </div>
            <div>
              <p className="font-medium text-gray-900">{title}</p>
              <p className="text-sm text-gray-500">{description}</p>
            </div>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Link href={href}>
      <Card className="transition-all hover:shadow-md hover:border-indigo-300 cursor-pointer">
        <CardContent className="p-4">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-indigo-100 p-2.5">
              <Icon className="h-5 w-5 text-indigo-600" />
            </div>
            <div>
              <p className="font-medium text-gray-900">{title}</p>
              <p className="text-sm text-gray-500">{description}</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
