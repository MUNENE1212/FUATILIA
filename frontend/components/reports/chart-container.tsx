/**
 * Chart Container Component
 *
 * A wrapper component for charts that provides consistent styling,
 * loading states, empty states, and responsive behavior.
 *
 * WHY: Standardized chart containers ensure consistent presentation
 * and error handling across all report charts.
 */

'use client';

import * as React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Cell,
} from 'recharts';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { EmptyState } from '@/components/dashboard/page-wrapper';
import { BarChart3, TrendingUp, PieChart as PieChartIcon } from 'lucide-react';
import { cn } from '@/lib/utils';

/**
 * Chart color palette for consistent styling
 */
export const CHART_COLORS = {
  primary: '#4F46E5', // indigo-600
  secondary: '#10B981', // green-500
  tertiary: '#F59E0B', // amber-500
  quaternary: '#EF4444', // red-500
  quinary: '#8B5CF6', // violet-500
  senary: '#06B6D4', // cyan-500
  income: '#10B981', // green
  expense: '#EF4444', // red
  neutral: '#6B7280', // gray
};

/**
 * Pie chart color palette
 */
export const PIE_COLORS = [
  CHART_COLORS.primary,
  CHART_COLORS.secondary,
  CHART_COLORS.tertiary,
  CHART_COLORS.quaternary,
  CHART_COLORS.quinary,
  CHART_COLORS.senary,
];

interface ChartContainerProps {
  /** Chart title */
  title: string;
  /** Chart description */
  description?: string;
  /** Chart content */
  children: React.ReactNode;
  /** Loading state */
  loading?: boolean;
  /** Empty state */
  isEmpty?: boolean;
  /** Empty state message */
  emptyMessage?: string;
  /** Additional class name */
  className?: string;
  /** Actions to display in header */
  actions?: React.ReactNode;
  /** Height of the chart area */
  height?: number;
}

/**
 * ChartContainer wrapper component for all charts.
 */
export function ChartContainer({
  title,
  description,
  children,
  loading = false,
  isEmpty = false,
  emptyMessage = 'No data available for this period',
  className,
  actions,
  height = 300,
}: ChartContainerProps) {
  const renderContent = () => {
    if (loading) {
      return (
        <div className="flex items-center justify-center" style={{ height }}>
          <div className="flex flex-col items-center gap-2">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
            <p className="text-sm text-gray-500">Loading chart...</p>
          </div>
        </div>
      );
    }

    if (isEmpty) {
      return (
        <div className="flex items-center justify-center" style={{ height: Math.max(height, 200) }}>
          <EmptyState
            icon={BarChart3}
            title="No data"
            description={emptyMessage}
          />
        </div>
      );
    }

    return children;
  };

  return (
    <Card className={cn('transition-shadow hover:shadow-md', className)}>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <div>
          <CardTitle className="text-lg">{title}</CardTitle>
          {description && (
            <p className="text-sm text-gray-500 mt-1">{description}</p>
          )}
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </CardHeader>
      <CardContent>
        {renderContent()}
      </CardContent>
    </Card>
  );
}

// ==================== BAR CHART ====================

interface BarChartDataPoint {
  [key: string]: string | number;
}

interface BarChartWrapperProps {
  /** Chart data */
  data: BarChartDataPoint[];
  /** X-axis data key */
  xKey: string;
  /** Bar configurations */
  bars: {
    dataKey: string;
    name: string;
    color?: string;
  }[];
  /** Chart height */
  height?: number;
  /** Show grid lines */
  showGrid?: boolean;
  /** Show legend */
  showLegend?: boolean;
  /** Format Y-axis values */
  formatYAxis?: (value: number) => string;
  /** Format tooltip values */
  formatTooltip?: (value: number, name: string) => string;
}

/**
 * BarChart wrapper with consistent styling
 */
export function BarChartWrapper({
  data,
  xKey,
  bars,
  height = 300,
  showGrid = true,
  showLegend = true,
  formatYAxis,
  formatTooltip,
}: BarChartWrapperProps) {
  const defaultFormatYAxis = (value: number) => {
    if (value >= 1000000) return `${(value / 1000000).toFixed(1)}M`;
    if (value >= 1000) return `${(value / 1000).toFixed(0)}K`;
    return `${value}`;
  };

  const defaultFormatTooltip = (value: number | undefined, _name?: string) => {
    if (value === undefined) return '';
    return new Intl.NumberFormat('en-KE', {
      style: 'currency',
      currency: 'KES',
      minimumFractionDigits: 0,
    }).format(value);
  };

  // Create a formatter function that matches the expected signature
  const tooltipFormatter = (value: number | undefined, name: string | undefined) => {
    const safeValue = value ?? 0;
    const safeName = name ?? '';
    if (formatTooltip) {
      return formatTooltip(safeValue, safeName);
    }
    return defaultFormatTooltip(safeValue, safeName);
  };

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
        {showGrid && <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />}
        <XAxis
          dataKey={xKey}
          tick={{ fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: '#E5E7EB' }}
        />
        <YAxis
          tick={{ fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: '#E5E7EB' }}
          tickFormatter={formatYAxis || defaultFormatYAxis}
        />
        <Tooltip
          formatter={tooltipFormatter}
          contentStyle={{
            backgroundColor: 'white',
            border: '1px solid #E5E7EB',
            borderRadius: '8px',
            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
          }}
        />
        {showLegend && <Legend />}
        {bars.map((bar, index) => (
          <Bar
            key={bar.dataKey}
            dataKey={bar.dataKey}
            name={bar.name}
            fill={bar.color || PIE_COLORS[index % PIE_COLORS.length]}
            radius={[4, 4, 0, 0]}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

// ==================== LINE CHART ====================

interface LineChartDataPoint {
  [key: string]: string | number;
}

interface LineChartWrapperProps {
  /** Chart data */
  data: LineChartDataPoint[];
  /** X-axis data key */
  xKey: string;
  /** Line configurations */
  lines: {
    dataKey: string;
    name: string;
    color?: string;
    strokeWidth?: number;
  }[];
  /** Chart height */
  height?: number;
  /** Show grid lines */
  showGrid?: boolean;
  /** Show legend */
  showLegend?: boolean;
  /** Show dots on line */
  showDots?: boolean;
  /** Format Y-axis values */
  formatYAxis?: (value: number) => string;
}

/**
 * LineChart wrapper with consistent styling
 */
export function LineChartWrapper({
  data,
  xKey,
  lines,
  height = 300,
  showGrid = true,
  showLegend = true,
  showDots = true,
  formatYAxis,
}: LineChartWrapperProps) {
  const defaultFormatYAxis = (value: number) => {
    if (value >= 1000000) return `${(value / 1000000).toFixed(1)}M`;
    if (value >= 1000) return `${(value / 1000).toFixed(0)}K`;
    return `${value}`;
  };

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
        {showGrid && <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />}
        <XAxis
          dataKey={xKey}
          tick={{ fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: '#E5E7EB' }}
        />
        <YAxis
          tick={{ fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: '#E5E7EB' }}
          tickFormatter={formatYAxis || defaultFormatYAxis}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: 'white',
            border: '1px solid #E5E7EB',
            borderRadius: '8px',
            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
          }}
        />
        {showLegend && <Legend />}
        {lines.map((line, index) => (
          <Line
            key={line.dataKey}
            type="monotone"
            dataKey={line.dataKey}
            name={line.name}
            stroke={line.color || PIE_COLORS[index % PIE_COLORS.length]}
            strokeWidth={line.strokeWidth || 2}
            dot={showDots ? { r: 4 } : false}
            activeDot={{ r: 6 }}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

// ==================== AREA CHART ====================

interface AreaChartDataPoint {
  [key: string]: string | number;
}

interface AreaChartWrapperProps {
  /** Chart data */
  data: AreaChartDataPoint[];
  /** X-axis data key */
  xKey: string;
  /** Area configurations */
  areas: {
    dataKey: string;
    name: string;
    color?: string;
    fillOpacity?: number;
  }[];
  /** Chart height */
  height?: number;
  /** Show grid lines */
  showGrid?: boolean;
  /** Show legend */
  showLegend?: boolean;
  /** Stack areas */
  stackOffset?: 'expand' | 'none';
  /** Format Y-axis values */
  formatYAxis?: (value: number) => string;
}

/**
 * AreaChart wrapper with consistent styling
 */
export function AreaChartWrapper({
  data,
  xKey,
  areas,
  height = 300,
  showGrid = true,
  showLegend = true,
  stackOffset = 'none',
  formatYAxis,
}: AreaChartWrapperProps) {
  const defaultFormatYAxis = (value: number) => {
    if (value >= 1000000) return `${(value / 1000000).toFixed(1)}M`;
    if (value >= 1000) return `${(value / 1000).toFixed(0)}K`;
    return `${value}`;
  };

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 20, right: 30, left: 20, bottom: 5 }} stackOffset={stackOffset}>
        {showGrid && <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />}
        <XAxis
          dataKey={xKey}
          tick={{ fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: '#E5E7EB' }}
        />
        <YAxis
          tick={{ fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: '#E5E7EB' }}
          tickFormatter={formatYAxis || defaultFormatYAxis}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: 'white',
            border: '1px solid #E5E7EB',
            borderRadius: '8px',
            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
          }}
        />
        {showLegend && <Legend />}
        {areas.map((area, index) => (
          <Area
            key={area.dataKey}
            type="monotone"
            dataKey={area.dataKey}
            name={area.name}
            stroke={area.color || PIE_COLORS[index % PIE_COLORS.length]}
            fill={area.color || PIE_COLORS[index % PIE_COLORS.length]}
            fillOpacity={area.fillOpacity || 0.3}
            strokeWidth={2}
          />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  );
}

// ==================== PIE CHART ====================

interface PieChartDataPoint {
  name: string;
  value: number;
  color?: string;
}

interface PieChartWrapperProps {
  /** Chart data */
  data: PieChartDataPoint[];
  /** Chart height */
  height?: number;
  /** Show legend */
  showLegend?: boolean;
  /** Show labels */
  showLabels?: boolean;
  /** Inner radius for donut chart */
  innerRadius?: number;
  /** Outer radius */
  outerRadius?: number;
  /** Format values */
  formatValue?: (value: number) => string;
}

/**
 * PieChart wrapper with consistent styling
 */
export function PieChartWrapper({
  data,
  height = 300,
  showLegend = true,
  showLabels = false,
  innerRadius = 0,
  outerRadius = 80,
  formatValue,
}: PieChartWrapperProps) {
  const defaultFormatValue = (value: number) => {
    return new Intl.NumberFormat('en-KE', {
      style: 'currency',
      currency: 'KES',
      minimumFractionDigits: 0,
    }).format(value);
  };

  const renderLabel = (entry: { name?: string; value: number }) => {
    const total = data.reduce((sum, item) => sum + item.value, 0);
    if (total === 0) return '0%';
    const percentage = ((entry.value / total) * 100).toFixed(1);
    return `${percentage}%`;
  };

  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie
          data={data}
          cx="50%"
          cy="50%"
          innerRadius={innerRadius}
          outerRadius={outerRadius}
          dataKey="value"
          nameKey="name"
          label={showLabels ? ({ value, name }) => renderLabel({ value, name }) : undefined}
          labelLine={showLabels}
        >
          {data.map((entry, index) => (
            <Cell
              key={`cell-${index}`}
              fill={entry.color || PIE_COLORS[index % PIE_COLORS.length]}
            />
          ))}
        </Pie>
        <Tooltip
          formatter={(value: number | undefined) => {
            if (value === undefined) return '';
            return formatValue ? formatValue(value) : defaultFormatValue(value);
          }}
          contentStyle={{
            backgroundColor: 'white',
            border: '1px solid #E5E7EB',
            borderRadius: '8px',
            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
          }}
        />
        {showLegend && (
          <Legend
            verticalAlign="bottom"
            height={36}
            formatter={(value) => <span className="text-sm text-gray-600">{value}</span>}
          />
        )}
      </PieChart>
    </ResponsiveContainer>
  );
}

export default ChartContainer;
