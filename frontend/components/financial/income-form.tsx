/**
 * Income Form Component
 *
 * A reusable form component for recording non-sale income.
 * Includes fields for category, amount, account, description,
 * and income date.
 *
 * WHY: Provides a consistent income recording interface for
 * tracking revenue from various sources beyond point-of-sale.
 */

'use client';

import * as React from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { SelectSimple, type SelectOption } from '@/components/ui/select';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { AlertCircle, DollarSign } from 'lucide-react';
import type {
  Income,
  IncomePayload,
  IncomeCategory,
  CashAccount,
} from '@/lib/types/financial';
import {
  INCOME_CATEGORIES,
} from '@/lib/types/financial';

/**
 * Props for the IncomeForm component
 */
interface IncomeFormProps {
  /** Existing income record to edit (null for new income) */
  income?: Income | null;
  /** Available cash accounts */
  accounts: CashAccount[];
  /** Callback when form is submitted */
  onSubmit: (data: IncomePayload) => Promise<void>;
  /** Callback when form is cancelled */
  onCancel: () => void;
  /** Whether the form is submitting */
  loading?: boolean;
}

/**
 * Category options for select
 */
const CATEGORY_OPTIONS: SelectOption[] = INCOME_CATEGORIES.map((c) => ({
  value: c.value,
  label: c.label,
}));

/**
 * Income Form Component
 */
export function IncomeForm({
  income,
  accounts,
  onSubmit,
  onCancel,
  loading = false,
}: IncomeFormProps) {
  const [error, setError] = React.useState<string | null>(null);

  // Form state
  const [formData, setFormData] = React.useState<IncomePayload>({
    category: income?.category || 'other',
    amount: income?.amount || 0,
    account_id: income?.account_id || accounts[0]?.id || 0,
    description: income?.description || '',
    income_date: income?.income_date || new Date().toISOString().split('T')[0],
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
    if (!formData.income_date) {
      setError('Please select a date');
      return;
    }

    try {
      await onSubmit(formData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to record income');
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
          <Label htmlFor="income_date">Date *</Label>
          <Input
            id="income_date"
            type="date"
            value={formData.income_date}
            onChange={(e) => setFormData({ ...formData, income_date: e.target.value })}
            required
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="amount">Amount (KES) *</Label>
          <div className="relative">
            <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <Input
              id="amount"
              type="number"
              step="0.01"
              min="0.01"
              value={formData.amount || ''}
              onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) || 0 })}
              placeholder="0.00"
              className="pl-10"
              required
            />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label htmlFor="category">Category *</Label>
          <SelectSimple
            options={CATEGORY_OPTIONS}
            value={formData.category}
            onChange={(value) => setFormData({ ...formData, category: value as IncomeCategory })}
            placeholder="Select category"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="account_id">Deposit To *</Label>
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
          placeholder="Enter income description (e.g., Consultation fee from ABC Corp)"
        />
      </div>

      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
        <h4 className="font-medium text-green-800 mb-2">Income Categories Guide</h4>
        <ul className="text-sm text-green-700 space-y-1">
          <li><strong>Sales:</strong> Revenue from product sales (not recorded via POS)</li>
          <li><strong>Services:</strong> Income from services rendered</li>
          <li><strong>Interest:</strong> Bank interest, investment returns</li>
          <li><strong>Refund:</strong> Money returned from suppliers or vendors</li>
          <li><strong>Investment:</strong> Returns from investments</li>
          <li><strong>Other:</strong> Any other income not covered above</li>
        </ul>
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t">
        <Button type="button" variant="outline" onClick={onCancel} disabled={loading}>
          Cancel
        </Button>
        <Button type="submit" disabled={loading}>
          {loading ? 'Saving...' : income ? 'Update Income' : 'Record Income'}
        </Button>
      </div>
    </form>
  );
}

export default IncomeForm;
