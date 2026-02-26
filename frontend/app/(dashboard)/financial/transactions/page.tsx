/**
 * Transactions List Page
 *
 * Displays all financial transactions with:
 * - Data table with sorting
 * - Filter by account, type, and date range
 * - Export to CSV/PDF functionality
 * - Pagination
 *
 * WHY: Provides detailed transaction history for auditing,
 * reconciliation, and financial analysis.
 */

'use client';

import * as React from 'react';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { SelectSimple, type SelectOption } from '@/components/ui/select';
import {
  Table,
  TableHeader,
  TableBody,
  TableHead,
  TableRow,
  TableCell,
  TableEmpty,
  TableLoading,
} from '@/components/ui/table';
import {
  Filter,
  ArrowUpRight,
  ArrowDownRight,
  ArrowRightLeft,
  ChevronLeft,
  ChevronRight,
  FileSpreadsheet,
  File,
} from 'lucide-react';
import type {
  Transaction,
  TransactionType,
  TransactionFilters,
  CashAccount,
} from '@/lib/types/financial';
import {
  formatCurrency,
  getTransactionTypeLabel,
  TRANSACTION_TYPES,
} from '@/lib/types/financial';

/**
 * Transaction type options for filter
 */
const TRANSACTION_TYPE_OPTIONS: SelectOption[] = [
  { value: '', label: 'All Types' },
  ...TRANSACTION_TYPES.map((t) => ({ value: t.value, label: t.label })),
];

/**
 * Sort configuration type
 */
interface SortConfig {
  column: string;
  direction: 'asc' | 'desc';
}

/**
 * Get icon for transaction type
 */
function getTransactionIcon(type: TransactionType) {
  if (type === 'deposit' || type === 'transfer_in') {
    return ArrowUpRight;
  }
  if (type === 'transfer_out') {
    return ArrowRightLeft;
  }
  return ArrowDownRight;
}

/**
 * Get color class for transaction type
 */
function getTransactionColor(type: TransactionType): string {
  if (type === 'deposit' || type === 'transfer_in') {
    return 'text-green-600';
  }
  if (type === 'transfer_out') {
    return 'text-blue-600';
  }
  return 'text-red-600';
}

/**
 * Get badge variant for transaction type
 */
function getTransactionBadgeVariant(type: TransactionType): 'default' | 'secondary' | 'outline' {
  if (type === 'deposit') return 'default';
  if (type === 'transfer_in' || type === 'transfer_out') return 'secondary';
  return 'outline';
}

/**
 * Format date for display
 */
function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString('en-KE', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

/**
 * Transactions List Page Component
 */
export default function TransactionsListPage() {
  const [transactions, setTransactions] = React.useState<Transaction[]>([]);
  const [accounts, setAccounts] = React.useState<CashAccount[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [exporting, setExporting] = React.useState(false);

  // Pagination state
  const [page, setPage] = React.useState(1);
  const [totalPages, setTotalPages] = React.useState(1);
  const [total, setTotal] = React.useState(0);
  const perPage = 20;

  // Filter state
  const [filters, setFilters] = React.useState<TransactionFilters>({
    account_id: undefined,
    type: undefined,
    start_date: '',
    end_date: '',
  });
  const [showFilters, setShowFilters] = React.useState(false);

  // Sort state
  const [sortConfig, setSortConfig] = React.useState<SortConfig>({
    column: 'created_at',
    direction: 'desc',
  });

  // Account options for filter
  const accountOptions: SelectOption[] = [
    { value: '', label: 'All Accounts' },
    ...accounts.map((a) => ({ value: a.id, label: a.name })),
  ];

  // Fetch accounts on mount
  React.useEffect(() => {
    const fetchAccounts = async () => {
      try {
        // In production: const response = await financialAPI.getAccounts();
        // Mock data
        const mockAccounts: CashAccount[] = [
          { id: 1, name: 'Main Cash', type: 'main_cash', balance: 45000, currency: 'KES', is_active: true, created_at: '', updated_at: '' },
          { id: 2, name: 'Petty Cash', type: 'petty_cash', balance: 5000, currency: 'KES', is_active: true, created_at: '', updated_at: '' },
          { id: 3, name: 'Bank Account', type: 'bank', balance: 125000, currency: 'KES', is_active: true, created_at: '', updated_at: '' },
          { id: 4, name: 'M-Pesa', type: 'mobile_money', balance: 15000, currency: 'KES', is_active: true, created_at: '', updated_at: '' },
        ];
        setAccounts(mockAccounts);
      } catch (error) {
        console.error('Failed to fetch accounts:', error);
      }
    };
    fetchAccounts();
  }, []);

  // Fetch transactions when filters/sort/page change
  React.useEffect(() => {
    const fetchTransactions = async () => {
      try {
        setLoading(true);
        // In production: const response = await financialAPI.getTransactions({ ...filters, page, per_page: perPage });
        // Mock data for development
        const mockTransactions: Transaction[] = [
          {
            id: 1,
            reference: 'TXN-2026-001',
            account_id: 1,
            account_name: 'Main Cash',
            type: 'deposit',
            amount: 25000,
            balance_after: 45000,
            description: 'Sales collection - Invoice #1234',
            created_at: '2026-02-19T14:30:00Z',
          },
          {
            id: 2,
            reference: 'TXN-2026-002',
            account_id: 1,
            account_name: 'Main Cash',
            type: 'withdrawal',
            amount: 5000,
            balance_after: 40000,
            description: 'Office supplies purchase',
            created_at: '2026-02-19T11:15:00Z',
          },
          {
            id: 3,
            reference: 'TXN-2026-003',
            account_id: 3,
            account_name: 'Bank Account',
            type: 'deposit',
            amount: 75000,
            balance_after: 125000,
            description: 'Client payment - ABC Company',
            created_at: '2026-02-18T16:45:00Z',
          },
          {
            id: 4,
            reference: 'TXN-2026-004',
            account_id: 3,
            account_name: 'Bank Account',
            type: 'transfer_out',
            amount: 20000,
            balance_after: 50000,
            description: 'Transfer to Main Cash',
            created_at: '2026-02-18T10:00:00Z',
          },
          {
            id: 5,
            reference: 'TXN-2026-005',
            account_id: 1,
            account_name: 'Main Cash',
            type: 'transfer_in',
            amount: 20000,
            balance_after: 45000,
            description: 'Transfer from Bank Account',
            created_at: '2026-02-18T10:00:00Z',
          },
          {
            id: 6,
            reference: 'TXN-2026-006',
            account_id: 4,
            account_name: 'M-Pesa',
            type: 'deposit',
            amount: 8500,
            balance_after: 15000,
            description: 'Mobile payment - Customer order',
            created_at: '2026-02-17T15:20:00Z',
          },
          {
            id: 7,
            reference: 'TXN-2026-007',
            account_id: 2,
            account_name: 'Petty Cash',
            type: 'withdrawal',
            amount: 1500,
            balance_after: 3500,
            description: 'Transport fare',
            created_at: '2026-02-17T09:30:00Z',
          },
          {
            id: 8,
            reference: 'TXN-2026-008',
            account_id: 1,
            account_name: 'Main Cash',
            type: 'withdrawal',
            amount: 12000,
            balance_after: 25000,
            description: 'Supplier payment - XYZ Traders',
            created_at: '2026-02-16T14:00:00Z',
          },
        ];

        // Apply filters (mock)
        let filtered = [...mockTransactions];
        if (filters.account_id) {
          filtered = filtered.filter((t) => t.account_id === filters.account_id);
        }
        if (filters.type) {
          filtered = filtered.filter((t) => t.type === filters.type);
        }
        if (filters.start_date) {
          filtered = filtered.filter((t) => new Date(t.created_at) >= new Date(filters.start_date!));
        }
        if (filters.end_date) {
          filtered = filtered.filter((t) => new Date(t.created_at) <= new Date(filters.end_date!));
        }

        // Apply sorting
        filtered.sort((a, b) => {
          let comparison = 0;
          if (sortConfig.column === 'created_at') {
            comparison = new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
          } else if (sortConfig.column === 'amount') {
            comparison = a.amount - b.amount;
          }
          return sortConfig.direction === 'desc' ? -comparison : comparison;
        });

        setTotal(filtered.length);
        setTotalPages(Math.ceil(filtered.length / perPage));
        setTransactions(filtered.slice((page - 1) * perPage, page * perPage));
      } catch (error) {
        console.error('Failed to fetch transactions:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchTransactions();
  }, [filters, sortConfig, page]);

  const handleSort = (column: string) => {
    setSortConfig((prev) => ({
      column,
      direction: prev.column === column && prev.direction === 'asc' ? 'desc' : 'asc',
    }));
  };

  const handleFilterChange = (key: keyof TransactionFilters, value: string | number | undefined) => {
    setFilters((prev) => ({ ...prev, [key]: value || undefined }));
    setPage(1); // Reset to first page when filter changes
  };

  const clearFilters = () => {
    setFilters({
      account_id: undefined,
      type: undefined,
      start_date: '',
      end_date: '',
    });
    setPage(1);
  };

  const hasActiveFilters = filters.account_id || filters.type || filters.start_date || filters.end_date;

  const handleExportCSV = async () => {
    try {
      setExporting(true);
      // In production: await financialAPI.exportTransactionsCSV(filters);
      // Mock: Create CSV from current data
      const headers = ['Date', 'Reference', 'Account', 'Type', 'Description', 'Amount', 'Balance After'];
      const rows = transactions.map((t) => [
        formatDate(t.created_at),
        t.reference,
        t.account_name,
        getTransactionTypeLabel(t.type),
        t.description || '',
        t.amount.toString(),
        t.balance_after.toString(),
      ]);

      const csvContent = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
      const blob = new Blob([csvContent], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `transactions-${new Date().toISOString().split('T')[0]}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Failed to export CSV:', error);
    } finally {
      setExporting(false);
    }
  };

  const handleExportPDF = async () => {
    try {
      setExporting(true);
      // In production: await financialAPI.exportTransactionsPDF(filters);
      // For now, just show an alert
      alert('PDF export will be implemented with a PDF library');
    } catch (error) {
      console.error('Failed to export PDF:', error);
    } finally {
      setExporting(false);
    }
  };

  return (
    <PageWrapper
      title="Transactions"
      description="View and manage all financial transactions"
      actions={
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowFilters(!showFilters)}
          >
            <Filter className="h-4 w-4 mr-2" />
            Filters
            {hasActiveFilters && (
              <Badge variant="default" className="ml-2">
                Active
              </Badge>
            )}
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleExportCSV}
            disabled={exporting || transactions.length === 0}
          >
            <FileSpreadsheet className="h-4 w-4 mr-2" />
            CSV
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleExportPDF}
            disabled={exporting || transactions.length === 0}
          >
            <File className="h-4 w-4 mr-2" />
            PDF
          </Button>
        </div>
      }
    >
      {/* Filters Panel */}
      {showFilters && (
        <Card className="mb-6">
          <CardContent className="p-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-2">
                <Label>Account</Label>
                <SelectSimple
                  options={accountOptions}
                  value={filters.account_id || ''}
                  onChange={(value) => handleFilterChange('account_id', value ? Number(value) : undefined)}
                  placeholder="All Accounts"
                />
              </div>
              <div className="space-y-2">
                <Label>Type</Label>
                <SelectSimple
                  options={TRANSACTION_TYPE_OPTIONS}
                  value={filters.type || ''}
                  onChange={(value) => handleFilterChange('type', value as TransactionType || undefined)}
                  placeholder="All Types"
                />
              </div>
              <div className="space-y-2">
                <Label>Start Date</Label>
                <Input
                  type="date"
                  value={filters.start_date || ''}
                  onChange={(e) => handleFilterChange('start_date', e.target.value || undefined)}
                />
              </div>
              <div className="space-y-2">
                <Label>End Date</Label>
                <Input
                  type="date"
                  value={filters.end_date || ''}
                  onChange={(e) => handleFilterChange('end_date', e.target.value || undefined)}
                />
              </div>
            </div>
            {hasActiveFilters && (
              <div className="mt-4 flex justify-end">
                <Button variant="ghost" size="sm" onClick={clearFilters}>
                  Clear Filters
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 mb-6">
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Total Transactions</p>
            <p className="text-2xl font-bold text-gray-900">{total}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Total Deposits</p>
            <p className="text-2xl font-bold text-green-600">
              {formatCurrency(
                transactions
                  .filter((t) => t.type === 'deposit' || t.type === 'transfer_in')
                  .reduce((sum, t) => sum + t.amount, 0)
              )}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Total Withdrawals</p>
            <p className="text-2xl font-bold text-red-600">
              {formatCurrency(
                transactions
                  .filter((t) => t.type === 'withdrawal')
                  .reduce((sum, t) => sum + t.amount, 0)
              )}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Transactions Table */}
      <Card>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead
                  sortable
                  sortDirection={sortConfig.column === 'created_at' ? sortConfig.direction : null}
                  onSort={() => handleSort('created_at')}
                >
                  Date
                </TableHead>
                <TableHead>Reference</TableHead>
                <TableHead>Account</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Description</TableHead>
                <TableHead
                  sortable
                  sortDirection={sortConfig.column === 'amount' ? sortConfig.direction : null}
                  onSort={() => handleSort('amount')}
                  className="text-right"
                >
                  Amount
                </TableHead>
                <TableHead className="text-right">Balance</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading ? (
                <TableLoading colSpan={7} />
              ) : transactions.length === 0 ? (
                <TableEmpty
                  message="No transactions found"
                  description="Try adjusting your filters or record a new transaction"
                  colSpan={7}
                />
              ) : (
                transactions.map((transaction) => {
                  const Icon = getTransactionIcon(transaction.type);
                  const colorClass = getTransactionColor(transaction.type);
                  const isIncome = transaction.type === 'deposit' || transaction.type === 'transfer_in';

                  return (
                    <TableRow key={transaction.id}>
                      <TableCell className="whitespace-nowrap">
                        {formatDate(transaction.created_at)}
                      </TableCell>
                      <TableCell>
                        <span className="font-mono text-sm">{transaction.reference}</span>
                      </TableCell>
                      <TableCell>{transaction.account_name}</TableCell>
                      <TableCell>
                        <Badge variant={getTransactionBadgeVariant(transaction.type)}>
                          {getTransactionTypeLabel(transaction.type)}
                        </Badge>
                      </TableCell>
                      <TableCell className="max-w-xs truncate">
                        {transaction.description || '-'}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className={`flex items-center justify-end gap-1 ${colorClass}`}>
                          <Icon className="h-4 w-4" />
                          <span className="font-semibold">
                            {isIncome ? '+' : '-'}{formatCurrency(transaction.amount)}
                          </span>
                        </div>
                      </TableCell>
                      <TableCell className="text-right font-medium">
                        {formatCurrency(transaction.balance_after)}
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-gray-500">
            Showing {(page - 1) * perPage + 1} to {Math.min(page * perPage, total)} of {total} transactions
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              <ChevronLeft className="h-4 w-4" />
              Previous
            </Button>
            <span className="text-sm text-gray-600">
              Page {page} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
            >
              Next
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </PageWrapper>
  );
}
