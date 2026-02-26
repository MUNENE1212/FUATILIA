/**
 * Expense Form Component
 *
 * A reusable form component for recording business expenses.
 * Includes fields for category, amount, account, description,
 * receipt upload, and recurring expense configuration.
 *
 * WHY: Provides a consistent expense recording interface across
 * the application with proper validation.
 */

'use client';

import * as React from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { SelectSimple, type SelectOption } from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { AlertCircle } from 'lucide-react';
import type {
  Expense,
  ExpensePayload,
  ExpenseCategory,
  RecurringFrequency,
  CashAccount,
} from '@/lib/types/financial';
import {
  EXPENSE_CATEGORIES,
  RECURRING_FREQUENCIES,
} from '@/lib/types/financial';

/**
 * Props for the ExpenseForm component
 */
interface ExpenseFormProps {
  /** Existing expense to edit (null for new expense) */
  expense?: Expense | null;
  /** Available cash accounts */
  accounts: CashAccount[];
  /** Callback when form is submitted */
  onSubmit: (data: ExpensePayload) => Promise<void>;
  /** Callback when form is cancelled */
  onCancel: () => void;
  /** Whether the form is submitting */
  loading?: boolean;
}

/**
 * Category options for select
 */
const CATEGORY_OPTIONS: SelectOption[] = EXPENSE_CATEGORIES.map((c) => ({
  value: c.value,
  label: c.label,
}));

/**
 * Frequency options for recurring expenses
 */
const FREQUENCY_OPTIONS: SelectOption[] = RECURRING_FREQUENCIES.map((f) => ({
  value: f.value,
  label: f.label,
}));

/**
 * Expense Form Component
 */
export function ExpenseForm({
  expense,
  accounts,
  onSubmit,
  onCancel,
  loading = false,
}: ExpenseFormProps) {
  const [error, setError] = React.useState<string | null>(null);

  // Form state
  const [formData, setFormData] = React.useState<ExpensePayload>({
    category: expense?.category || 'other',
    amount: expense?.amount || 0,
    account_id: expense?.account_id || accounts[0]?.id || 0,
    description: expense?.description || '',
    expense_date: expense?.expense_date || new Date().toISOString().split('T')[0],
    receipt_url: expense?.receipt_url || '',
    is_recurring: expense?.is_recurring || false,
    recurring_frequency: expense?.recurring_frequency || undefined,
  });

  // Account options
  const accountOptions: SelectOption[] = accounts.map((a) => ({
    value: a.id,
    label: `${a.name} (${a.type.replace('_', ' ')})`,
  }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validate required fields
    if (!formData.amount || formData.amount <= 0) {
      setError('Please enter a valid amount');
      return;
    }
    if (!formData.account_id) {
      setError('Please select an account');
      return;
    }
    if (!formData.expense_date) {
      setError('Please select a date');
      return;
    }

    try {
      await onSubmit(formData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save expense');
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && (
        <Alert variant="error">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label htmlFor="expense_date">Date *</Label>
          <Input
            id="expense_date"
            type="date"
            value={formData.expense_date}
            onChange={(e) => setFormData({ ...formData, expense_date: e.target.value })}
            required
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="amount">Amount (KES) *</Label>
          <Input
            id="amount"
            type="number"
            step="0.01"
            min="0.01"
            value={formData.amount || ''}
            onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) || 0 })}
            placeholder="0.00"
            required
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label htmlFor="category">Category *</Label>
          <SelectSimple
            options={CATEGORY_OPTIONS}
            value={formData.category}
            onChange={(value) => setFormData({ ...formData, category: value as ExpenseCategory })}
            placeholder="Select category"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="account_id">Paid From *</Label>
          <SelectSimple
            options={accountOptions}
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
          placeholder="Enter expense description (e.g., Monthly rent payment)"
        />
      </div>

      <div className="flex items-start space-x-2 pt-2">
        <Checkbox
          id="is_recurring"
          checked={formData.is_recurring}
          onCheckedChange={(checked) =>
            setFormData({
              ...formData,
              is_recurring: checked as boolean,
              recurring_frequency: checked ? 'monthly' : undefined,
            })
          }
        />
        <div className="grid gap-1.5 leading-none">
          <Label htmlFor="is_recurring" className="cursor-pointer font-medium">
            Recurring Expense
          </Label>
          <p className="text-sm text-gray-500">
            Check if this expense repeats on a regular schedule
          </p>
        </div>
      </div>

      {formData.is_recurring && (
        <div className="space-y-2 pl-6 border-l-2 border-indigo-200">
          <Label htmlFor="recurring_frequency">Frequency *</Label>
          <SelectSimple
            options={FREQUENCY_OPTIONS}
            value={formData.recurring_frequency || ''}
            onChange={(value) =>
              setFormData({ ...formData, recurring_frequency: value as RecurringFrequency })
            }
            placeholder="How often does this expense recur?"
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
          Upload a receipt image or PDF for record keeping
        </p>
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t">
        <Button type="button" variant="outline" onClick={onCancel} disabled={loading}>
          Cancel
        </Button>
        <Button type="submit" disabled={loading}>
          {loading ? 'Saving...' : expense ? 'Update Expense' : 'Record Expense'}
        </Button>
      </div>
    </form>
  );
}

export default ExpenseForm;
