/**
 * Export Buttons Component
 *
 * Provides buttons for exporting reports in various formats (PDF, CSV).
 * Handles download logic and loading states.
 *
 * WHY: Standardized export functionality ensures consistent behavior
 * across all reports and provides a good user experience.
 */

'use client';

import * as React from 'react';
import { Download, FileText, FileSpreadsheet, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import type { ExportFormat } from '@/lib/types/reports';

interface ExportButtonsProps {
  /** Export handler - receives format and should return blob or handle download */
  onExport: (format: ExportFormat) => Promise<void> | void;
  /** Available export formats */
  formats?: ExportFormat[];
  /** Additional class name */
  className?: string;
  /** Disabled state */
  disabled?: boolean;
  /** Show as dropdown or inline buttons */
  variant?: 'buttons' | 'dropdown';
}

/**
 * ExportButtons component for exporting reports.
 */
export function ExportButtons({
  onExport,
  formats = ['pdf', 'csv'],
  className,
  disabled = false,
  variant = 'buttons',
}: ExportButtonsProps) {
  const [exporting, setExporting] = React.useState<ExportFormat | null>(null);
  const [showDropdown, setShowDropdown] = React.useState(false);
  const dropdownRef = React.useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  React.useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setShowDropdown(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  /**
   * Handle export button click
   */
  const handleExport = async (format: ExportFormat) => {
    try {
      setExporting(format);
      await onExport(format);
      setShowDropdown(false);
    } catch (error) {
      console.error(`Export failed (${format}):`, error);
    } finally {
      setExporting(null);
    }
  };

  /**
   * Get icon for export format
   */
  const getFormatIcon = (format: ExportFormat) => {
    switch (format) {
      case 'pdf':
        return <FileText className="h-4 w-4" />;
      case 'csv':
        return <FileSpreadsheet className="h-4 w-4" />;
      case 'excel':
        return <FileSpreadsheet className="h-4 w-4" />;
      default:
        return <Download className="h-4 w-4" />;
    }
  };

  /**
   * Get label for export format
   */
  const getFormatLabel = (format: ExportFormat) => {
    switch (format) {
      case 'pdf':
        return 'Export PDF';
      case 'csv':
        return 'Export CSV';
      case 'excel':
        return 'Export Excel';
      default:
        return 'Export';
    }
  };

  if (variant === 'buttons') {
    return (
      <div className={cn('flex items-center gap-2', className)}>
        {formats.map((format) => (
          <Button
            key={format}
            variant="outline"
            size="sm"
            onClick={() => handleExport(format)}
            disabled={disabled || exporting !== null}
          >
            {exporting === format ? (
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            ) : (
              getFormatIcon(format)
            )}
            {getFormatLabel(format)}
          </Button>
        ))}
      </div>
    );
  }

  // Dropdown variant
  return (
    <div className={cn('relative', className)} ref={dropdownRef}>
      <Button
        variant="outline"
        size="sm"
        onClick={() => setShowDropdown(!showDropdown)}
        disabled={disabled || exporting !== null}
      >
        {exporting ? (
          <Loader2 className="h-4 w-4 mr-2 animate-spin" />
        ) : (
          <Download className="h-4 w-4 mr-2" />
        )}
        Export
      </Button>

      {showDropdown && (
        <div className="absolute right-0 mt-2 w-48 rounded-md bg-white shadow-lg ring-1 ring-black ring-opacity-5 z-10">
          <div className="py-1">
            {formats.map((format) => (
              <button
                key={format}
                onClick={() => handleExport(format)}
                disabled={exporting === format}
                className="flex items-center w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 disabled:opacity-50"
              >
                {exporting === format ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <span className="mr-2">{getFormatIcon(format)}</span>
                )}
                {getFormatLabel(format)}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Hook for handling report exports
 *
 * @param reportType - Type of report being exported
 * @param exportFn - Function that returns the blob data
 * @returns Export handler function
 */
export function useReportExport(
  reportType: string,
  exportFn: (format: ExportFormat) => Promise<Blob>
) {
  const handleExport = React.useCallback(
    async (format: ExportFormat) => {
      try {
        const blob = await exportFn(format);

        // Create download link
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${reportType}_report.${format === 'excel' ? 'xlsx' : format}`;

        // Trigger download
        document.body.appendChild(link);
        link.click();

        // Cleanup
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
      } catch (error) {
        console.error('Export failed:', error);
        throw error;
      }
    },
    [reportType, exportFn]
  );

  return handleExport;
}

export default ExportButtons;
