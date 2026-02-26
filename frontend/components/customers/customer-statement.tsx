/**
 * Customer Statement Component
 *
 * Displays a customer's account statement with transaction history,
 * balance summary, and options to print or export.
 *
 * WHY: Provides customers with a clear view of their account activity
 * and outstanding balance for reconciliation and record-keeping.
 */

'use client';

import * as React from 'react';
import { useQuery } from '@tanstack/react-query';
import { customersAPI } from '@/lib/api-client';
import type {
  Customer,
  CustomerStatement,
  StatementLineItem,
} from '@/lib/types/customers';
import { formatCurrency } from '@/lib/types/sales';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Table,
  TableHeader,
  TableBody,
  TableHead,
  TableRow,
  TableCell,
  TableLoading,
  TableEmpty,
} from '@/components/ui/table';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  Calendar,
  Printer,
  Download,
  FileText,
  ArrowUpRight,
  ArrowDownRight,
  AlertCircle,
  RefreshCw,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface CustomerStatementProps {
  /** Customer to show statement for */
  customer: Customer;
  /** Whether the component is in a modal */
  inModal?: boolean;
  /** Callback when statement is printed */
  onPrint?: () => void;
}

/**
 * Format date for display
 */
function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString('en-KE', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

/**
 * Transaction type badge
 */
function TransactionTypeBadge({ type }: { type: StatementLineItem['type'] }) {
  const styles = {
    purchase: 'bg-red-100 text-red-700',
    payment: 'bg-green-100 text-green-700',
    adjustment: 'bg-yellow-100 text-yellow-700',
  };

  const icons = {
    purchase: <ArrowUpRight className="h-3 w-3" />,
    payment: <ArrowDownRight className="h-3 w-3" />,
    adjustment: <RefreshCw className="h-3 w-3" />,
  };

  return (
    <span className={cn('inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium', styles[type])}>
      {icons[type]}
      {type.charAt(0).toUpperCase() + type.slice(1)}
    </span>
  );
}

/**
 * Customer Statement component.
 */
export function CustomerStatementComponent({
  customer,
  inModal = false,
  onPrint,
}: CustomerStatementProps) {
  // Date range state - default to last 30 days
  const today = new Date();
  const thirtyDaysAgo = new Date(today);
  thirtyDaysAgo.setDate(thirtyDaysAgo.getDate() - 30);

  const [startDate, setStartDate] = React.useState(
    thirtyDaysAgo.toISOString().split('T')[0]
  );
  const [endDate, setEndDate] = React.useState(
    today.toISOString().split('T')[0]
  );

  // Fetch statement data
  const {
    data: statementData,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['customer-statement', customer.id, startDate, endDate],
    queryFn: () => customersAPI.getCustomerStatement(customer.id, {
      start_date: startDate,
      end_date: endDate,
    }),
    enabled: !!customer.id && !!startDate && !!endDate,
  });

  const statement: CustomerStatement | undefined = statementData?.data;
  const transactions = statement?.transactions || [];

  // Handle print
  const handlePrint = () => {
    onPrint?.();
    window.print();
  };

  // Handle export to CSV
  const handleExport = () => {
    if (!statement) return;

    const headers = ['Date', 'Type', 'Reference', 'Description', 'Debit', 'Credit', 'Balance'];
    const rows = transactions.map((t: StatementLineItem) => [
      formatDate(t.date),
      t.type,
      t.reference,
      t.description,
      t.debit > 0 ? t.debit.toFixed(2) : '',
      t.credit > 0 ? t.credit.toFixed(2) : '',
      t.balance.toFixed(2),
    ]);

    // Add summary rows
    rows.push([]);
    rows.push(['', '', '', 'Opening Balance', '', '', statement.opening_balance.toFixed(2)]);
    rows.push(['', '', '', 'Total Debits', statement.summary.total_debits.toFixed(2), '', '']);
    rows.push(['', '', '', 'Total Credits', '', statement.summary.total_credits.toFixed(2), '']);
    rows.push(['', '', '', 'Closing Balance', '', '', statement.closing_balance.toFixed(2)]);

    const csvContent = [
      headers.join(','),
      ...rows.map((row) => row.map((cell) => `"${cell}"`).join(',')),
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `statement-${customer.name.replace(/\s+/g, '-')}-${startDate}-to-${endDate}.csv`;
    link.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className={cn('space-y-6', inModal && 'max-h-[70vh] overflow-auto')}>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">Account Statement</h2>
          <p className="text-sm text-gray-500">{customer.name}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={handlePrint}>
            <Printer className="h-4 w-4 mr-2" />
            Print
          </Button>
          <Button variant="outline" size="sm" onClick={handleExport} disabled={!statement}>
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
        </div>
      </div>

      {/* Date Range Filter */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base flex items-center gap-2">
            <Calendar className="h-4 w-4" />
            Statement Period
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="start-date">From</Label>
              <Input
                id="start-date"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                max={endDate}
              />
            </div>
            <div>
              <Label htmlFor="end-date">To</Label>
              <Input
                id="end-date"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                min={startDate}
                max={today.toISOString().split('T')[0]}
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Error State */}
      {error && (
        <Alert variant="error">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Failed to load statement. Please try again.
          </AlertDescription>
        </Alert>
      )}

      {/* Summary Cards */}
      {statement && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-gray-500 uppercase">Opening Balance</p>
              <p className={cn(
                'text-lg font-semibold',
                statement.opening_balance > 0 ? 'text-red-600' : 'text-gray-900'
              )}>
                {formatCurrency(statement.opening_balance)}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-gray-500 uppercase">Total Debits</p>
              <p className="text-lg font-semibold text-red-600">
                {formatCurrency(statement.summary.total_debits)}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-gray-500 uppercase">Total Credits</p>
              <p className="text-lg font-semibold text-green-600">
                {formatCurrency(statement.summary.total_credits)}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-gray-500 uppercase">Closing Balance</p>
              <p className={cn(
                'text-lg font-semibold',
                statement.closing_balance > 0 ? 'text-red-600' : 'text-green-600'
              )}>
                {formatCurrency(statement.closing_balance)}
              </p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Transactions Table */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base flex items-center gap-2">
            <FileText className="h-4 w-4" />
            Transactions
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Reference</TableHead>
                <TableHead>Description</TableHead>
                <TableHead className="text-right">Debit</TableHead>
                <TableHead className="text-right">Credit</TableHead>
                <TableHead className="text-right">Balance</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {isLoading ? (
                <TableLoading colSpan={7} />
              ) : transactions.length === 0 ? (
                <TableEmpty
                  message="No transactions in this period"
                  description="Try selecting a different date range"
                  colSpan={7}
                />
              ) : (
                transactions.map((transaction: StatementLineItem, index: number) => (
                  <TableRow key={index}>
                    <TableCell className="whitespace-nowrap">
                      {formatDate(transaction.date)}
                    </TableCell>
                    <TableCell>
                      <TransactionTypeBadge type={transaction.type} />
                    </TableCell>
                    <TableCell className="font-mono text-sm">
                      {transaction.reference}
                    </TableCell>
                    <TableCell className="max-w-xs truncate">
                      {transaction.description}
                    </TableCell>
                    <TableCell className="text-right font-mono">
                      {transaction.debit > 0 ? formatCurrency(transaction.debit) : '-'}
                    </TableCell>
                    <TableCell className="text-right font-mono">
                      {transaction.credit > 0 ? formatCurrency(transaction.credit) : '-'}
                    </TableCell>
                    <TableCell className={cn(
                      'text-right font-mono font-medium',
                      transaction.balance > 0 ? 'text-red-600' : 'text-gray-900'
                    )}>
                      {formatCurrency(transaction.balance)}
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Customer Info Footer */}
      {statement && (
        <div className="text-sm text-gray-500 border-t pt-4">
          <p><strong>Customer:</strong> {statement.customer.name}</p>
          {statement.customer.phone && (
            <p><strong>Phone:</strong> {statement.customer.phone}</p>
          )}
          {statement.customer.email && (
            <p><strong>Email:</strong> {statement.customer.email}</p>
          )}
          <p className="mt-2">
            <strong>Statement Period:</strong> {formatDate(statement.period.start_date)} to {formatDate(statement.period.end_date)}
          </p>
        </div>
      )}
    </div>
  );
}

export default CustomerStatementComponent;
