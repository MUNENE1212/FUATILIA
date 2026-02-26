/**
 * Dashboard Page - SmartBiz v2
 * Main dashboard landing page after login
 *
 * Displays overview statistics, recent activity, and quick actions.
 */

'use client';

import { useAuth } from '@/lib/contexts/AuthContext';
import { PageWrapper, PageSection, EmptyState } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import {
  Plus,
  ShoppingCart,
  Package,
  Users,
  DollarSign,
  TrendingUp,
  TrendingDown,
} from 'lucide-react';

/**
 * Stat card component for displaying key metrics
 */
interface StatCardProps {
  title: string;
  value: string;
  change?: string;
  changeType?: 'positive' | 'negative' | 'neutral';
  icon: React.ComponentType<{ className?: string }>;
}

function StatCard({ title, value, change, changeType = 'neutral', icon: Icon }: StatCardProps) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className="mt-2 text-3xl font-bold text-gray-900">{value}</p>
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
        <div className="rounded-full bg-indigo-100 p-3">
          <Icon className="h-6 w-6 text-indigo-600" />
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();

  // Sample stats - in production, these would come from an API
  const stats = [
    {
      title: 'Total Sales',
      value: '$12,450',
      change: '+12.5% from last month',
      changeType: 'positive' as const,
      icon: DollarSign,
    },
    {
      title: 'Orders',
      value: '156',
      change: '+8 from last week',
      changeType: 'positive' as const,
      icon: ShoppingCart,
    },
    {
      title: 'Products',
      value: '48',
      change: '3 low stock',
      changeType: 'negative' as const,
      icon: Package,
    },
    {
      title: 'Customers',
      value: '1,205',
      change: '+45 this month',
      changeType: 'positive' as const,
      icon: Users,
    },
  ];

  return (
    <PageWrapper
      title="Dashboard"
      description={`Welcome back, ${user?.full_name || 'User'}!`}
      actions={
        <Button>
          <Plus className="h-4 w-4 mr-2" />
          New Sale
        </Button>
      }
    >
      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        {stats.map((stat) => (
          <StatCard key={stat.title} {...stat} />
        ))}
      </div>

      {/* Quick Actions Section */}
      <PageSection title="Quick Actions" description="Common tasks you might want to perform">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Button variant="outline" className="justify-start h-auto py-4">
            <ShoppingCart className="h-5 w-5 mr-3 text-indigo-600" />
            <div className="text-left">
              <p className="font-medium">New Sale</p>
              <p className="text-xs text-gray-500">Start a new transaction</p>
            </div>
          </Button>
          <Button variant="outline" className="justify-start h-auto py-4">
            <Package className="h-5 w-5 mr-3 text-indigo-600" />
            <div className="text-left">
              <p className="font-medium">Add Product</p>
              <p className="text-xs text-gray-500">Add new inventory item</p>
            </div>
          </Button>
          <Button variant="outline" className="justify-start h-auto py-4">
            <Users className="h-5 w-5 mr-3 text-indigo-600" />
            <div className="text-left">
              <p className="font-medium">Add Customer</p>
              <p className="text-xs text-gray-500">Register new customer</p>
            </div>
          </Button>
          <Button variant="outline" className="justify-start h-auto py-4">
            <TrendingUp className="h-5 w-5 mr-3 text-indigo-600" />
            <div className="text-left">
              <p className="font-medium">View Reports</p>
              <p className="text-xs text-gray-500">See analytics</p>
            </div>
          </Button>
        </div>
      </PageSection>

      {/* Recent Activity */}
      <PageSection title="Recent Activity" description="Your latest transactions and updates">
        <EmptyState
          icon={ShoppingCart}
          title="No recent activity"
          description="Start making sales to see your activity here"
          action={
            <Button>
              <Plus className="h-4 w-4 mr-2" />
              Create First Sale
            </Button>
          }
        />
      </PageSection>

      {/* User Profile Info */}
      <PageSection title="Your Profile">
        <dl className="grid grid-cols-1 gap-x-6 gap-y-4 sm:grid-cols-2">
          <div>
            <dt className="text-sm font-medium text-gray-500">Full name</dt>
            <dd className="mt-1 text-sm text-gray-900">{user?.full_name}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Email</dt>
            <dd className="mt-1 text-sm text-gray-900">{user?.email}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Roles</dt>
            <dd className="mt-1 text-sm text-gray-900">
              {user?.roles?.join(', ') || 'No roles assigned'}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Verified</dt>
            <dd className="mt-1 text-sm text-gray-900">
              {user?.is_verified ? 'Yes' : 'No - Please verify your email'}
            </dd>
          </div>
        </dl>
      </PageSection>
    </PageWrapper>
  );
}
