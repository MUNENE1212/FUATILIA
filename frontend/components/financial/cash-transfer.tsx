/**
 * Cash Transfer Component
 *
 * A component for transferring funds between cash accounts.
 * Supports selection of source and destination accounts,
 * amount entry, and transfer notes.
 *
 * WHY: Provides a clean interface for internal fund transfers
 * between different business accounts.
 */

'use client';

import * as React from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { SelectSimple, type SelectOption } from '@/components/ui/select';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  ArrowRightLeft,
  AlertCircle,
  AlertTriangle,
  CheckCircle,
} from 'lucide-react';
import type {
  CashAccount,
  CashTransferPayload,
} from '@/lib/types/financial';
import { formatCurrency } from '@/lib/types/financial';

/**
 * Props for the CashTransfer component
 */
interface CashTransferProps {
  /** Available cash accounts */
  accounts: CashAccount[];
  /** Callback when transfer is submitted */
  onTransfer: (data: CashTransferPayload) => Promise<void>;
  /** Whether the transfer is submitting */
  loading?: boolean;
  /** Optional callback when cancel is clicked */
  onCancel?: () => void;
  /** Pre-selected source account */
  defaultFromAccountId?: number;
  /** Pre-selected destination account */
  defaultToAccountId?: number;
}

/**
 * Cash Transfer Component
 */
export function CashTransfer({
  accounts,
  onTransfer,
  loading = false,
  onCancel,
  defaultFromAccountId,
  defaultToAccountId,
}: CashTransferProps) {
  const [error, setError] = React.useState<string | null>(null);
  const [success, setSuccess] = React.useState<string | null>(null);
  const [showConfirmation, setShowConfirmation] = React.useState(false);

  // Form state
  const [fromAccountId, setFromAccountId] = React.useState<number>(
    defaultFromAccountId || accounts[0]?.id || 0
  );
  const [toAccountId, setToAccountId] = React.useState<number>(
    defaultToAccountId || accounts[1]?.id || 0
  );
  const [amount, setAmount] = React.useState<number>(0);
  const [notes, setNotes] = React.useState<string>('');

  // Get selected accounts
  const fromAccount = accounts.find((a) => a.id === fromAccountId);
  const toAccount = accounts.find((a) => a.id === toAccountId);

  // Account options for selects
  const accountOptions: SelectOption[] = accounts.map((a) => ({
    value: a.id,
    label: `${a.name} (${formatCurrency(a.balance)})`,
  }));

  // Filter options for destination (exclude source)
  const toAccountOptions = accountOptions.filter((opt) => opt.value !== fromAccountId);

  // Validate transfer
  const validateTransfer = (): boolean => {
    setError(null);

    if (!fromAccountId) {
      setError('Please select a source account');
      return false;
    }
    if (!toAccountId) {
      setError('Please select a destination account');
      return false;
    }
    if (fromAccountId === toAccountId) {
      setError('Source and destination accounts must be different');
      return false;
    }
    if (amount <= 0) {
      setError('Please enter a valid amount');
      return false;
    }
    if (fromAccount && amount > fromAccount.balance) {
      setError(`Insufficient funds in ${fromAccount.name}. Available: ${formatCurrency(fromAccount.balance)}`);
      return false;
    }

    return true;
  };

  const handlePreview = (e: React.FormEvent) => {
    e.preventDefault();
    if (validateTransfer()) {
      setShowConfirmation(true);
    }
  };

  const handleConfirmTransfer = async () => {
    if (!validateTransfer()) return;

    try {
      await onTransfer({
        from_account_id: fromAccountId,
        to_account_id: toAccountId,
        amount,
        notes: notes || undefined,
      });

      setSuccess(`Successfully transferred ${formatCurrency(amount)} from ${fromAccount?.name} to ${toAccount?.name}`);
      setShowConfirmation(false);

      // Reset form
      setAmount(0);
      setNotes('');

      // Clear success message after 5 seconds
      setTimeout(() => setSuccess(null), 5000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Transfer failed');
      setShowConfirmation(false);
    }
  };

  const handleSwapAccounts = () => {
    const temp = fromAccountId;
    setFromAccountId(toAccountId);
    setToAccountId(temp);
  };

  if (showConfirmation) {
    return (
      <Card className="border-indigo-200 bg-indigo-50/50">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-indigo-900">
            <AlertCircle className="h-5 w-5" />
            Confirm Transfer
          </CardTitle>
          <CardDescription>
            Please review the transfer details before confirming
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="bg-white rounded-lg p-4 space-y-3 border">
            <div className="flex justify-between items-center">
              <span className="text-gray-500">From:</span>
              <span className="font-medium">{fromAccount?.name}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-500">To:</span>
              <span className="font-medium">{toAccount?.name}</span>
            </div>
            <div className="flex justify-between items-center border-t pt-3">
              <span className="text-gray-500">Amount:</span>
              <span className="font-bold text-lg">{formatCurrency(amount)}</span>
            </div>
            {notes && (
              <div className="flex justify-between items-center">
                <span className="text-gray-500">Notes:</span>
                <span className="text-sm">{notes}</span>
              </div>
            )}
          </div>

          {fromAccount && amount > fromAccount.balance * 0.8 && (
            <Alert variant="error">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                Warning: This transfer will leave less than 20% of the current balance in {fromAccount.name}
              </AlertDescription>
            </Alert>
          )}

          <div className="flex gap-3">
            <Button
              variant="outline"
              className="flex-1"
              onClick={() => setShowConfirmation(false)}
              disabled={loading}
            >
              Cancel
            </Button>
            <Button
              className="flex-1"
              onClick={handleConfirmTransfer}
              disabled={loading}
            >
              {loading ? 'Processing...' : 'Confirm Transfer'}
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <ArrowRightLeft className="h-5 w-5" />
          Transfer Funds
        </CardTitle>
        <CardDescription>
          Move money between your cash accounts
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handlePreview} className="space-y-4">
          {error && (
            <Alert variant="error">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {success && (
            <Alert className="bg-green-50 border-green-200 text-green-800">
              <CheckCircle className="h-4 w-4 text-green-600" />
              <AlertDescription>{success}</AlertDescription>
            </Alert>
          )}

          <div className="space-y-2">
            <Label htmlFor="from_account">From Account</Label>
            <SelectSimple
              options={accountOptions}
              value={fromAccountId}
              onChange={(value) => setFromAccountId(Number(value))}
              placeholder="Select source account"
            />
            {fromAccount && (
              <p className="text-sm text-gray-500">
                Available: {formatCurrency(fromAccount.balance)}
              </p>
            )}
          </div>

          <div className="flex justify-center">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={handleSwapAccounts}
              disabled={!fromAccountId || !toAccountId}
            >
              <ArrowRightLeft className="h-4 w-4 mr-2" />
              Swap Accounts
            </Button>
          </div>

          <div className="space-y-2">
            <Label htmlFor="to_account">To Account</Label>
            <SelectSimple
              options={toAccountOptions}
              value={toAccountId}
              onChange={(value) => setToAccountId(Number(value))}
              placeholder="Select destination account"
            />
            {toAccount && (
              <p className="text-sm text-gray-500">
                Current Balance: {formatCurrency(toAccount.balance)}
              </p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="amount">Amount (KES)</Label>
            <Input
              id="amount"
              type="number"
              step="0.01"
              min="0.01"
              value={amount || ''}
              onChange={(e) => setAmount(parseFloat(e.target.value) || 0)}
              placeholder="0.00"
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="notes">Notes (Optional)</Label>
            <Input
              id="notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Reason for transfer (e.g., Petty cash replenishment)"
            />
          </div>

          <div className="flex gap-3 pt-4">
            {onCancel && (
              <Button
                type="button"
                variant="outline"
                className="flex-1"
                onClick={onCancel}
                disabled={loading}
              >
                Cancel
              </Button>
            )}
            <Button type="submit" className="flex-1" disabled={loading || !fromAccountId || !toAccountId || amount <= 0}>
              Preview Transfer
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

export default CashTransfer;
