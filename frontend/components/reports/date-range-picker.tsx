/**
 * Date Range Picker Component
 *
 * A flexible date range picker with preset options and custom date selection.
 * Provides common date range presets for reports filtering.
 *
 * WHY: Standardized date range selection improves user experience
 * and ensures consistent date filtering across all reports.
 */

'use client';

import * as React from 'react';
import { CalendarIcon } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import {
  DateRangePreset,
  DateRangeFilter,
  getDateRangeFromPreset,
  getDateRangePresetLabel,
} from '@/lib/types/reports';

/**
 * Preset options for quick date range selection
 */
const PRESET_OPTIONS: DateRangePreset[] = [
  'today',
  'yesterday',
  'last_7_days',
  'last_30_days',
  'this_month',
  'last_month',
  'this_quarter',
  'this_year',
];

interface DateRangePickerProps {
  /** Current selected date range */
  value?: DateRangeFilter;
  /** Callback when date range changes */
  onChange: (range: DateRangeFilter) => void;
  /** Show custom date inputs */
  showCustomDates?: boolean;
  /** Additional class name */
  className?: string;
  /** Disabled state */
  disabled?: boolean;
}

/**
 * DateRangePicker component for selecting report date ranges.
 * Supports preset options and custom date input.
 */
export function DateRangePicker({
  value,
  onChange,
  showCustomDates = true,
  className,
  disabled = false,
}: DateRangePickerProps) {
  const [selectedPreset, setSelectedPreset] = React.useState<DateRangePreset | 'custom'>(
    value?.preset || 'last_7_days'
  );

  // Internal state for custom dates
  const [customStartDate, setCustomStartDate] = React.useState<string>(
    value?.start_date ? value.start_date.split('T')[0] : ''
  );
  const [customEndDate, setCustomEndDate] = React.useState<string>(
    value?.end_date ? value.end_date.split('T')[0] : ''
  );

  // Sync internal state with external value
  React.useEffect(() => {
    if (value?.preset) {
      setSelectedPreset(value.preset);
    }
    if (value?.start_date) {
      setCustomStartDate(value.start_date.split('T')[0]);
    }
    if (value?.end_date) {
      setCustomEndDate(value.end_date.split('T')[0]);
    }
  }, [value]);

  /**
   * Handle preset selection
   */
  const handlePresetChange = (preset: DateRangePreset) => {
    setSelectedPreset(preset);
    const range = getDateRangeFromPreset(preset);
    onChange(range);
  };

  /**
   * Handle custom date input changes
   */
  const handleCustomDateChange = (type: 'start' | 'end', dateValue: string) => {
    if (type === 'start') {
      setCustomStartDate(dateValue);
    } else {
      setCustomEndDate(dateValue);
    }

    // Only trigger onChange if both dates are set
    if ((type === 'start' && dateValue && customEndDate) || (type === 'end' && customStartDate && dateValue)) {
      setSelectedPreset('custom');
      const startDate = type === 'start' ? dateValue : customStartDate;
      const endDate = type === 'end' ? dateValue : customEndDate;

      onChange({
        start_date: new Date(startDate).toISOString(),
        end_date: new Date(endDate + 'T23:59:59').toISOString(),
        preset: 'custom',
      });
    }
  };

  return (
    <div className={cn('flex flex-col gap-4 sm:flex-row sm:items-end', className)}>
      {/* Preset buttons */}
      <div className="flex flex-wrap gap-2">
        {PRESET_OPTIONS.map((preset) => (
          <Button
            key={preset}
            variant={selectedPreset === preset ? 'default' : 'outline'}
            size="sm"
            onClick={() => handlePresetChange(preset)}
            disabled={disabled}
            className="text-xs"
          >
            {getDateRangePresetLabel(preset)}
          </Button>
        ))}
      </div>

      {/* Custom date inputs */}
      {showCustomDates && (
        <div className="flex items-center gap-2">
          <CalendarIcon className="h-4 w-4 text-gray-400" />
          <input
            type="date"
            value={customStartDate}
            onChange={(e) => handleCustomDateChange('start', e.target.value)}
            disabled={disabled}
            className="rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:bg-gray-100"
          />
          <span className="text-gray-400">to</span>
          <input
            type="date"
            value={customEndDate}
            onChange={(e) => handleCustomDateChange('end', e.target.value)}
            disabled={disabled}
            className="rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:bg-gray-100"
          />
        </div>
      )}
    </div>
  );
}

export default DateRangePicker;
