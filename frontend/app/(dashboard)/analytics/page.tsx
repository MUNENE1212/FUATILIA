/**
 * Analytics Hub Page
 *
 * Main analytics page with embedded Metabase dashboards,
 * JWT-signed embedding for security, and dashboard navigation tabs.
 */

'use client';

import React, { useState, useEffect } from 'react';
import {
  BarChart3,
  Package,
  DollarSign,
  Users,
  TrendingUp,
  Calendar,
  Filter,
} from 'lucide-react';
import { EmbeddedDashboard } from '@/components/analytics/embedded-dashboard';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

// Dashboard type definition
type DashboardType = 'sales' | 'inventory' | 'financial' | 'customers' | 'executive';

// Dashboard configuration
interface DashboardConfig {
  id: DashboardType;
  name: string;
  icon: React.ElementType;
  description: string;
}

const DASHBOARDS: DashboardConfig[] = [
  {
    id: 'executive',
    name: 'Executive Summary',
    icon: TrendingUp,
    description: 'High-level KPIs and business overview',
  },
  {
    id: 'sales',
    name: 'Sales Analytics',
    icon: BarChart3,
    description: 'Sales trends, performance, and targets',
  },
  {
    id: 'inventory',
    name: 'Inventory Analytics',
    icon: Package,
    description: 'Stock levels, turnover, and alerts',
  },
  {
    id: 'financial',
    name: 'Financial Analytics',
    icon: DollarSign,
    description: 'Cash flow, expenses, and P&L',
  },
  {
    id: 'customers',
    name: 'Customer Analytics',
    icon: Users,
    description: 'Customer behavior and retention',
  },
];

// Date range options
const DATE_RANGES = [
  { value: 'today', label: 'Today' },
  { value: 'yesterday', label: 'Yesterday' },
  { value: 'past7days', label: 'Last 7 Days' },
  { value: 'past30days', label: 'Last 30 Days' },
  { value: 'thisweek', label: 'This Week' },
  { value: 'lastweek', label: 'Last Week' },
  { value: 'thismonth', label: 'This Month' },
  { value: 'lastmonth', label: 'Last Month' },
  { value: 'thisquarter', label: 'This Quarter' },
  { value: 'past90days', label: 'Last 90 Days' },
  { value: 'thisyear', label: 'This Year' },
  { value: 'past12months', label: 'Last 12 Months' },
];

export default function AnalyticsPage(): React.JSX.Element {
  const [activeDashboard, setActiveDashboard] = useState<DashboardType>('executive');
  const [tenantId, setTenantId] = useState<string>('');
  const [selectedDateRange, setSelectedDateRange] = useState<string>('past30days');
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Fetch tenant ID from context or session
  useEffect(() => {
    // In production, this would come from auth context or session
    const fetchTenantId = async (): Promise<void> => {
      try {
        const response = await fetch('/api/v1/auth/me');
        if (response.ok) {
          const data = await response.json();
          setTenantId(data.tenant_id || 'demo-tenant');
        } else {
          // Fallback for demo
          setTenantId('demo-tenant');
        }
      } catch {
        // Fallback for demo
        setTenantId('demo-tenant');
      } finally {
        setIsLoading(false);
      }
    };

    fetchTenantId();
  }, []);

  /**
   * Handle dashboard change
   */
  const handleDashboardChange = (dashboard: DashboardType): void => {
    setActiveDashboard(dashboard);
  };

  /**
   * Handle date range change
   */
  const handleDateRangeChange = (dateRange: string): void => {
    setSelectedDateRange(dateRange);
  };

  /**
   * Get current dashboard config
   */
  const getCurrentDashboard = (): DashboardConfig | undefined => {
    return DASHBOARDS.find(d => d.id === activeDashboard);
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading analytics...</p>
        </div>
      </div>
    );
  }

  const currentDashboard = getCurrentDashboard();

  return (
    <div className="container mx-auto px-4 py-6 max-w-7xl">
      {/* Page Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Business Analytics
        </h1>
        <p className="text-gray-600">
          Comprehensive insights and data-driven decisions for your business
        </p>
      </div>

      {/* Quick Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Today&apos;s Revenue</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">KES 45,231</div>
            <p className="text-xs text-muted-foreground">
              +20.1% from yesterday
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Today&apos;s Sales</CardTitle>
            <BarChart3 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">127</div>
            <p className="text-xs text-muted-foreground">
              +12 transactions
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Low Stock Items</CardTitle>
            <Package className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-600">8</div>
            <p className="text-xs text-muted-foreground">
              Require attention
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Customers</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">1,248</div>
            <p className="text-xs text-muted-foreground">
              +23 this month
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Filters Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6 p-4 bg-white rounded-lg border border-gray-200">
        <div className="flex items-center gap-2">
          <Calendar className="h-5 w-5 text-gray-500" />
          <span className="text-sm font-medium text-gray-700">Date Range:</span>
          <Select value={selectedDateRange} onValueChange={handleDateRangeChange}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Select date range" />
            </SelectTrigger>
            <SelectContent>
              {DATE_RANGES.map(range => (
                <SelectItem key={range.value} value={range.value}>
                  {range.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex items-center gap-2">
          <Filter className="h-5 w-5 text-gray-500" />
          <span className="text-sm font-medium text-gray-700">Filters:</span>
          <Button variant="outline" size="sm">
            Clear Filters
          </Button>
        </div>
      </div>

      {/* Dashboard Tabs */}
      <Tabs
        value={activeDashboard}
        onValueChange={(value) => handleDashboardChange(value as DashboardType)}
        className="space-y-4"
      >
        <TabsList className="grid grid-cols-2 md:grid-cols-5 gap-2 h-auto p-2 bg-gray-100">
          {DASHBOARDS.map(dashboard => {
            const Icon = dashboard.icon;
            return (
              <TabsTrigger
                key={dashboard.id}
                value={dashboard.id}
                className="flex items-center gap-2 py-3 data-[state=active]:bg-white"
              >
                <Icon className="h-4 w-4" />
                <span className="hidden md:inline">{dashboard.name}</span>
              </TabsTrigger>
            );
          })}
        </TabsList>

        {DASHBOARDS.map(dashboard => (
          <TabsContent key={dashboard.id} value={dashboard.id} className="mt-4">
            {/* Dashboard Description */}
            <div className="mb-4 p-4 bg-blue-50 border border-blue-200 rounded-lg">
              <h3 className="font-semibold text-blue-900">{dashboard.name}</h3>
              <p className="text-sm text-blue-700">{dashboard.description}</p>
            </div>

            {/* Embedded Dashboard */}
            <EmbeddedDashboard
              dashboardType={dashboard.id}
              tenantId={tenantId}
              height={800}
              showTitle={true}
              showRefresh={true}
              showFullscreenToggle={true}
              theme="light"
              filters={{
                dateRange: selectedDateRange,
              }}
              onLoad={() => {
                console.log(`${dashboard.name} loaded successfully`);
              }}
              onError={(error) => {
                console.error(`Error loading ${dashboard.name}:`, error);
              }}
            />
          </TabsContent>
        ))}
      </Tabs>

      {/* Help Section */}
      <div className="mt-8 p-6 bg-gray-50 rounded-lg border border-gray-200">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">
          Need Help Understanding Your Analytics?
        </h3>
        <p className="text-gray-600 mb-4">
          Our AI assistant can help you interpret your business data and provide actionable insights.
        </p>
        <Button variant="outline" className="flex items-center gap-2">
          <BarChart3 className="h-4 w-4" />
          Ask BI Bot
        </Button>
      </div>

      {/* Dashboard Navigation Shortcuts */}
      <div className="mt-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        {DASHBOARDS.map(dashboard => {
          const Icon = dashboard.icon;
          const isActive = activeDashboard === dashboard.id;
          return (
            <button
              key={dashboard.id}
              onClick={() => handleDashboardChange(dashboard.id)}
              className={`p-4 rounded-lg border-2 transition-all text-left ${
                isActive
                  ? 'border-blue-500 bg-blue-50'
                  : 'border-gray-200 bg-white hover:border-blue-300'
              }`}
            >
              <div className="flex items-center gap-3 mb-2">
                <div
                  className={`p-2 rounded-lg ${
                    isActive ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-600'
                  }`}
                >
                  <Icon className="h-5 w-5" />
                </div>
                <h4
                  className={`font-medium ${
                    isActive ? 'text-blue-900' : 'text-gray-900'
                  }`}
                >
                  {dashboard.name}
                </h4>
              </div>
              <p className="text-sm text-gray-600 line-clamp-2">
                {dashboard.description}
              </p>
            </button>
          );
        })}
      </div>
    </div>
  );
}
