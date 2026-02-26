/**
 * Expenses Management Page
 *
 * Displays and manages business expenses including:
 * - List of expenses with filtering
 * - Expense categories (Rent, Utilities, Salaries, etc.)
 * - Add/Edit expense functionality
 * - Recurring expenses tracking
 *
 * WHY: Comprehensive expense tracking helps business owners
 * monitor spending patterns and control costs.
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
import { Checkbox } from '@/components/ui/checkbox';
import { Dialog, DialogFooter } from '@/components/ui/dialog';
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
  Plus,
  Pencil,
  Trash2,
  Filter,
  Repeat,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import type {
  Expense,
  ExpenseCategory,
  ExpensePayload,
  ExpenseFilters,
  CashAccount,
} from '@/lib/types/financial';
import {
  formatCurrency,
  getExpenseCategoryLabel,
  EXPENSE_CATEGORIES,
  RECURRING_FREQUENCIES,
} from '@/lib/types/financial';

/**
 * Expense category options for select
 */
const CATEGORY_OPTIONS: SelectOption[] = [
  { value: '', label: 'All Categories' },
  ...EXPENSE_CATEGORIES.map((c) => ({ value: c.value, label: c.label })),
];

/**
 * Category select options for form
 */
const CATEGORY_FORM_OPTIONS: SelectOption[] = EXPENSE_CATEGORIES.map((c) => ({
  value: c.value,
  label: c.label,
}));

/**
 * Recurring frequency options for form
 */
const FREQUENCY_OPTIONS: SelectOption[] = RECURRING_FREQUENCIES.map((f) => ({
  value: f.value,
  label: f.label,
}));

/**
 * Get badge color for expense category
 */
function getCategoryColor(category: ExpenseCategory): string {
  const colors: Record<ExpenseCategory, string> = {
    rent: 'bg-purple-100 text-purple-800',
    utilities: 'bg-yellow-100 text-yellow-800',
    salaries: 'bg-green-100 text-green-800',
    supplies: 'bg-blue-100 text-blue-800',
    marketing: 'bg-pink-100 text-pink-800',
    maintenance: 'bg-orange-100 text-orange-800',
    transport: 'bg-cyan-100 text-cyan-800',
    insurance: 'bg-indigo-100 text-indigo-800',
    taxes: 'bg-red-100 text-red-800',
    other: 'bg-gray-100 text-gray-800',
  };
  return colors[category] || 'bg-gray-100 text-gray-800';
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
 * Expenses Management Page Component
 */
export default function ExpensesPage() {
  const [expenses, setExpenses] = React.useState<Expense[]>([]);
  const [accounts, setAccounts] = React.useState<CashAccount[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [formOpen, setFormOpen] = React.useState(false);
  const [formLoading, setFormLoading] = React.useState(false);
  const [selectedExpense, setSelectedExpense] = React.useState<Expense | null>(null);

  // Pagination state
  const [page, setPage] = React.useState(1);
  const [totalPages, setTotalPages] = React.useState(1);
  const [total, setTotal] = React.useState(0);
  const perPage = 20;

  // Filter state
  const [filters, setFilters] = React.useState<ExpenseFilters>({
    category: undefined,
    account_id: undefined,
    is_recurring: undefined,
  });
  const [showFilters, setShowFilters] = React.useState(false);

  // Form state
  const [formData, setFormData] = React.useState<ExpensePayload>({
    category: 'other',
    amount: 0,
    account_id: 0,
    description: '',
    expense_date: new Date().toISOString().split('T')[0],
    receipt_url: '',
    is_recurring: false,
    recurring_frequency: undefined,
  });

  // Account options for select
  const accountOptions: SelectOption[] = [
    { value: '', label: 'All Accounts' },
    ...accounts.map((a) => ({ value: a.id, label: a.name })),
  ];

  const accountFormOptions: SelectOption[] = accounts.map((a) => ({
    value: a.id,
    label: a.name,
  }));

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
        ];
        setAccounts(mockAccounts);
      } catch (error) {
        console.error('Failed to fetch accounts:', error);
      }
    };
    fetchAccounts();
  }, []);

  // Fetch expenses
  React.useEffect(() => {
    const fetchExpenses = async () => {
      try {
        setLoading(true);
        // In production: const response = await financialAPI.getExpenses({ ...filters, page, per_page: perPage });
        // Mock data for development
        const mockExpenses: Expense[] = [
          {
            id: 1,
            category: 'rent',
            amount: 50000,
            account_id: 3,
            account_name: 'Bank Account',
            description: 'Monthly shop rent - February 2026',
            is_recurring: true,
            recurring_frequency: 'monthly',
            expense_date: '2026-02-01',
            created_at: '2026-02-01T09:00:00Z',
            updated_at: '2026-02-01T09:00:00Z',
          },
          {
            id: 2,
            category: 'salaries',
            amount: 85000,
            account_id: 3,
            account_name: 'Bank Account',
            description: 'Staff salaries - February 2026',
            is_recurring: true,
            recurring_frequency: 'monthly',
            expense_date: '2026-02-05',
            created_at: '2026-02-05T10:00:00Z',
            updated_at: '2026-02-05T10:00:00Z',
          },
          {
            id: 3,
            category: 'utilities',
            amount: 8500,
            account_id: 1,
            account_name: 'Main Cash',
            description: 'Electricity bill - January 2026',
            is_recurring: true,
            recurring_frequency: 'monthly',
            expense_date: '2026-02-10',
            created_at: '2026-02-10T14:30:00Z',
            updated_at: '2026-02-10T14:30:00Z',
          },
          {
            id: 4,
            category: 'supplies',
            amount: 15000,
            account_id: 1,
            account_name: 'Main Cash',
            description: 'Office supplies and stationery',
            is_recurring: false,
            expense_date: '2026-02-15',
            created_at: '2026-02-15T11:00:00Z',
            updated_at: '2026-02-15T11:00:00Z',
          },
          {
            id: 5,
            category: 'marketing',
            amount: 5000,
            account_id: 2,
            account_name: 'Petty Cash',
            description: 'Social media advertising',
            is_recurring: false,
            expense_date: '2026-02-17',
            created_at: '2026-02-17T16:00:00Z',
            updated_at: '2026-02-17T16:00:00Z',
          },
          {
            id: 6,
            category: 'transport',
            amount: 3500,
            account_id: 2,
            account_name: 'Petty Cash',
            description: 'Delivery costs',
            is_recurring: false,
            expense_date: '2026-02-18',
            created_at: '2026-02-18T09:30:00Z',
            updated_at: '2026-02-18T09:30:00Z',
          },
          {
            id: 7,
            category: 'maintenance',
            amount: 12000,
            account_id: 1,
            account_name: 'Main Cash',
            description: 'AC repair and maintenance',
            is_recurring: false,
            expense_date: '2026-02-19',
            created_at: '2026-02-19T15:00:00Z',
            updated_at: '2026-02-19T15:00:00Z',
          },
        ];

        // Apply filters
        let filtered = [...mockExpenses];
        if (filters.category) {
          filtered = filtered.filter((e) => e.category === filters.category);
        }
        if (filters.account_id) {
          filtered = filtered.filter((e) => e.account_id === filters.account_id);
        }
        if (filters.is_recurring !== undefined) {
          filtered = filtered.filter((e) => e.is_recurring === filters.is_recurring);
        }

        setTotal(filtered.length);
        setTotalPages(Math.ceil(filtered.length / perPage));
        setExpenses(filtered.slice((page - 1) * perPage, page * perPage));
      } catch (error) {
        console.error('Failed to fetch expenses:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchExpenses();
  }, [filters, page]);

  const handleFilterChange = (key: keyof ExpenseFilters, value: string | number | boolean | undefined) => {
    setFilters((prev) => ({ ...prev, [key]: value || undefined }));
    setPage(1);
  };

  const clearFilters = () => {
    setFilters({
      category: undefined,
      account_id: undefined,
      is_recurring: undefined,
    });
    setPage(1);
  };

  const hasActiveFilters = filters.category || filters.account_id || filters.is_recurring !== undefined;

  const handleAddNew = () => {
    setSelectedExpense(null);
    setFormData({
      category: 'other',
      amount: 0,
      account_id: accounts[0]?.id || 0,
      description: '',
      expense_date: new Date().toISOString().split('T')[0],
      receipt_url: '',
      is_recurring: false,
      recurring_frequency: undefined,
    });
    setFormOpen(true);
  };

  const handleEdit = (expense: Expense) => {
    setSelectedExpense(expense);
    setFormData({
      category: expense.category,
      amount: expense.amount,
      account_id: expense.account_id,
      description: expense.description || '',
      expense_date: expense.expense_date,
      receipt_url: expense.receipt_url || '',
      is_recurring: expense.is_recurring,
      recurring_frequency: expense.recurring_frequency,
    });
    setFormOpen(true);
  };

  const handleDelete = async (expense: Expense) => {
    if (confirm(`Are you sure you want to delete this expense of ${formatCurrency(expense.amount)}?`)) {
      // In production: await financialAPI.deleteExpense(expense.id);
      // For now, just remove from local state
      setExpenses((prev) => prev.filter((e) => e.id !== expense.id));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormLoading(true);
    try {
      // In production: await financialAPI.createExpense(formData) or financialAPI.updateExpense(id, formData)
      console.log('Submit expense:', formData);
      setFormOpen(false);
      // Refresh expenses list (in production)
    } catch (error) {
      console.error('Failed to save expense:', error);
    } finally {
      setFormLoading(false);
    }
  };

  // Calculate totals
  const totalExpenses = expenses.reduce((sum, e) => sum + e.amount, 0);
  const recurringExpenses = expenses.filter((e) => e.is_recurring).reduce((sum, e) => sum + e.amount, 0);

  return (
    <PageWrapper
      title="Expenses"
      description="Track and manage your business expenses"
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
          <Button onClick={handleAddNew}>
            <Plus className="h-4 w-4 mr-2" />
            Add Expense
          </Button>
        </div>
      }
    >
      {/* Filters Panel */}
      {showFilters && (
        <Card className="mb-6">
          <CardContent className="p-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="space-y-2">
                <Label>Category</Label>
                <SelectSimple
                  options={CATEGORY_OPTIONS}
                  value={filters.category || ''}
                  onChange={(value) => handleFilterChange('category', value as ExpenseCategory || undefined)}
                  placeholder="All Categories"
                />
              </div>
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
                <Label>Recurring</Label>
                <SelectSimple
                  options={[
                    { value: '', label: 'All' },
                    { value: 'true', label: 'Recurring Only' },
                    { value: 'false', label: 'One-time Only' },
                  ]}
                  value={filters.is_recurring === undefined ? '' : String(filters.is_recurring)}
                  onChange={(value) =>
                    handleFilterChange('is_recurring', value === '' ? undefined : value === 'true')
                  }
                  placeholder="All"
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
            <p className="text-sm text-gray-500">Total Expenses</p>
            <p className="text-2xl font-bold text-red-600">{formatCurrency(totalExpenses)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Recurring Monthly</p>
            <p className="text-2xl font-bold text-gray-900">{formatCurrency(recurringExpenses)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Expense Count</p>
            <p className="text-2xl font-bold text-gray-900">{total}</p>
          </CardContent>
        </Card>
      </div>

      {/* Expenses Table */}
      <Card>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Description</TableHead>
                <TableHead>Account</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Recurring</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading ? (
                <TableLoading colSpan={7} />
              ) : expenses.length === 0 ? (
                <TableEmpty
                  message="No expenses found"
                  description="Record your first expense to start tracking your spending"
                  colSpan={7}
                />
              ) : (
                expenses.map((expense) => (
                  <TableRow key={expense.id}>
                    <TableCell className="whitespace-nowrap">
                      {formatDate(expense.expense_date)}
                    </TableCell>
                    <TableCell>
                      <Badge className={getCategoryColor(expense.category)}>
                        {getExpenseCategoryLabel(expense.category)}
                      </Badge>
                    </TableCell>
                    <TableCell className="max-w-xs truncate">
                      {expense.description || '-'}
                    </TableCell>
                    <TableCell>{expense.account_name}</TableCell>
                    <TableCell className="font-semibold text-red-600">
                      {formatCurrency(expense.amount)}
                    </TableCell>
                    <TableCell>
                      {expense.is_recurring ? (
                        <div className="flex items-center gap-1">
                          <Repeat className="h-4 w-4 text-indigo-600" />
                          <span className="text-sm text-gray-600 capitalize">
                            {expense.recurring_frequency}
                          </span>
                        </div>
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleEdit(expense)}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(expense)}
                          className="text-red-600 hover:text-red-700 hover:bg-red-50"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-gray-500">
            Showing {(page - 1) * perPage + 1} to {Math.min(page * perPage, total)} of {total} expenses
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

      {/* Expense Form Dialog */}
      <Dialog
        isOpen={formOpen}
        onClose={() => setFormOpen(false)}
        title={selectedExpense ? 'Edit Expense' : 'Add New Expense'}
        description={
          selectedExpense
            ? 'Update the expense details below.'
            : 'Record a new business expense.'
        }
        size="lg"
      >
        <form onSubmit={handleSubmit}>
          <div className="grid gap-4 py-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="expense_date">Date</Label>
                <Input
                  id="expense_date"
                  type="date"
                  value={formData.expense_date}
                  onChange={(e) => setFormData({ ...formData, expense_date: e.target.value })}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="amount">Amount</Label>
                <Input
                  id="amount"
                  type="number"
                  step="0.01"
                  min="0"
                  value={formData.amount}
                  onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) || 0 })}
                  placeholder="0.00"
                  required
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="category">Category</Label>
                <SelectSimple
                  options={CATEGORY_FORM_OPTIONS}
                  value={formData.category}
                  onChange={(value) => setFormData({ ...formData, category: value as ExpenseCategory })}
                  placeholder="Select category"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="account">Account</Label>
                <SelectSimple
                  options={accountFormOptions}
                  value={formData.account_id}
                  onChange={(value) => setFormData({ ...formData, account_id: Number(value) })}
                  placeholder="Select account"
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="description">Description</Label>
              <Input
                id="description"
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                placeholder="Enter expense description"
              />
            </div>

            <div className="flex items-center space-x-2">
              <Checkbox
                id="is_recurring"
                checked={formData.is_recurring}
                onCheckedChange={(checked) =>
                  setFormData({ ...formData, is_recurring: checked as boolean, recurring_frequency: checked ? 'monthly' : undefined })
                }
              />
              <Label htmlFor="is_recurring" className="cursor-pointer">
                This is a recurring expense
              </Label>
            </div>

            {formData.is_recurring && (
              <div className="space-y-2">
                <Label htmlFor="recurring_frequency">Frequency</Label>
                <SelectSimple
                  options={FREQUENCY_OPTIONS}
                  value={formData.recurring_frequency || ''}
                  onChange={(value) =>
                    setFormData({ ...formData, recurring_frequency: value as ExpensePayload['recurring_frequency'] })
                  }
                  placeholder="Select frequency"
                />
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="receipt">Receipt (Optional)</Label>
              <Input
                id="receipt"
                type="file"
                accept="image/*,.pdf"
                className="cursor-pointer"
              />
              <p className="text-xs text-gray-500">
                Upload receipt image or PDF (placeholder - not functional in demo)
              </p>
            </div>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={formLoading}>
              {formLoading ? 'Saving...' : selectedExpense ? 'Update Expense' : 'Add Expense'}
            </Button>
          </DialogFooter>
        </form>
      </Dialog>
    </PageWrapper>
  );
}
