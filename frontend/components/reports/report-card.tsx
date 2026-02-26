/**
 * Report Card Component
 *
 * A summary stat card for displaying key metrics in reports.
 * Supports icons, values, changes, and color themes.
 *
 * WHY: Consistent stat cards improve visual consistency
 * and make reports easier to scan and understand.
 */

'use client';

import * as React from 'react';
import { TrendingUp, TrendingDown, Minus, type LucideIcon } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';

/**
 * Change type for displaying trend indicators
 */
export type ChangeType = 'positive' | 'negative' | 'neutral';

interface ReportCardProps {
  /** Card title */
  title: string;
  /** Main value to display */
  value: string | number;
  /** Optional change indicator */
  change?: string;
  /** Change type for styling */
  changeType?: ChangeType;
  /** Optional icon */
  icon?: LucideIcon;
  /** Icon background color */
  iconBgColor?: string;
  /** Icon color */
  iconColor?: string;
  /** Optional subtitle */
  subtitle?: string;
  /** Additional class name */
  className?: string;
  /** Click handler */
  onClick?: () => void;
  /** Loading state */
  loading?: boolean;
}

/**
 * ReportCard component for displaying summary statistics.
 */
export function ReportCard({
  title,
  value,
  change,
  changeType = 'neutral',
  icon: Icon,
  iconBgColor = 'bg-indigo-100',
  iconColor = 'text-indigo-600',
  subtitle,
  className,
  onClick,
  loading = false,
}: ReportCardProps) {
  const getChangeIcon = () => {
    switch (changeType) {
      case 'positive':
        return <TrendingUp className="h-4 w-4" />;
      case 'negative':
        return <TrendingDown className="h-4 w-4" />;
      default:
        return <Minus className="h-4 w-4" />;
    }
  };

  const getChangeColor = () => {
    switch (changeType) {
      case 'positive':
        return 'text-green-600';
      case 'negative':
        return 'text-red-600';
      default:
        return 'text-gray-500';
    }
  };

  if (loading) {
    return (
      <Card className={cn('transition-shadow hover:shadow-md', onClick && 'cursor-pointer', className)}>
        <CardContent className="p-6">
          <div className="flex items-center justify-between animate-pulse">
            <div className="flex-1">
              <div className="h-4 w-24 bg-gray-200 rounded" />
              <div className="h-8 w-32 bg-gray-200 rounded mt-2" />
            </div>
            <div className="h-12 w-12 bg-gray-200 rounded-full" />
          </div>
        </CardContent>
      </Card>
    );
  }

  const content = (
    <CardContent className="p-6">
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className="mt-2 text-2xl font-bold text-gray-900">{value}</p>
          {subtitle && (
            <p className="mt-1 text-xs text-gray-400">{subtitle}</p>
          )}
          {change && (
            <div className={cn('mt-2 flex items-center gap-1', getChangeColor())}>
              {getChangeIcon()}
              <span className="text-sm font-medium">{change}</span>
            </div>
          )}
        </div>
        {Icon && (
          <div className={cn('rounded-full p-3', iconBgColor)}>
            <Icon className={cn('h-6 w-6', iconColor)} />
          </div>
        )}
      </div>
    </CardContent>
  );

  return (
    <Card
      className={cn(
        'transition-shadow hover:shadow-md',
        onClick && 'cursor-pointer hover:border-indigo-300',
        className
      )}
      onClick={onClick}
    >
      {content}
    </Card>
  );
}

/**
 * Compact version of ReportCard for inline display
 */
interface CompactReportCardProps {
  /** Card title */
  title: string;
  /** Main value to display */
  value: string | number;
  /** Change type for styling */
  changeType?: ChangeType;
  /** Additional class name */
  className?: string;
}

export function CompactReportCard({
  title,
  value,
  changeType = 'neutral',
  className,
}: CompactReportCardProps) {
  const getValueColor = () => {
    switch (changeType) {
      case 'positive':
        return 'text-green-600';
      case 'negative':
        return 'text-red-600';
      default:
        return 'text-gray-900';
    }
  };

  return (
    <div className={cn('rounded-lg bg-gray-50 p-4', className)}>
      <p className="text-xs font-medium text-gray-500">{title}</p>
      <p className={cn('mt-1 text-lg font-semibold', getValueColor())}>{value}</p>
    </div>
  );
}

export default ReportCard;
