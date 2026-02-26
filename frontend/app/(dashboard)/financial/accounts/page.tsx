/**
 * Cash Accounts Management Page
 *
 * Displays and manages cash accounts including:
 * - List of all cash accounts (Main Cash, Petty Cash, Bank, Mobile Money)
 * - Account balances and details
 * - Add/Edit account functionality
 * - View transactions per account
 *
 * WHY: Centralized account management provides clear visibility into
 * cash positions across different accounts and payment methods.
 */

'use client';

import * as React from 'react';
import { PageWrapper, EmptyState } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Dialog, DialogFooter } from '@/components/ui/dialog';
import { SelectSimple, type SelectOption } from '@/components/ui/select';
import {
  Wallet,
  Building2,
  Smartphone,
  Plus,
  Pencil,
  Eye,
  TrendingUp,
} from 'lucide-react';
import type {
  CashAccount,
  AccountType,
  AccountPayload,
  Transaction,
} from '@/lib/types/financial';
import {
  formatCurrency,
  getAccountTypeLabel,
  ACCOUNT_TYPES,
} from '@/lib/types/financial';

/**
 * Get background color for account type
 */
function getAccountBgColor(type: AccountType): string {
  switch (type) {
    case 'main_cash':
      return 'bg-green-100';
    case 'petty_cash':
      return 'bg-yellow-100';
    case 'bank':
      return 'bg-blue-100';
    case 'mobile_money':
      return 'bg-purple-100';
    default:
      return 'bg-gray-100';
  }
}

/**
 * Get icon color for account type
 */
function getAccountIconColor(type: AccountType): string {
  switch (type) {
    case 'main_cash':
      return 'text-green-600';
    case 'petty_cash':
      return 'text-yellow-600';
    case 'bank':
      return 'text-blue-600';
    case 'mobile_money':
      return 'text-purple-600';
    default:
      return 'text-gray-600';
  }
}

/**
 * Account type options for select
 */
const ACCOUNT_TYPE_OPTIONS: SelectOption[] = ACCOUNT_TYPES.map((t) => ({
  value: t.value,
  label: t.label,
}));

/**
 * Account card component
 */
interface AccountCardProps {
  account: CashAccount;
  onViewTransactions: (account: CashAccount) => void;
  onEdit: (account: CashAccount) => void;
}

function AccountCard({ account, onViewTransactions, onEdit }: AccountCardProps) {
  const bgColor = getAccountBgColor(account.type);
  const iconColor = getAccountIconColor(account.type);

  // Get the appropriate icon based on account type
  const renderIcon = () => {
    const iconProps = { className: `h-6 w-6 ${iconColor}` };
    switch (account.type) {
      case 'main_cash':
      case 'petty_cash':
        return <Wallet {...iconProps} />;
      case 'bank':
        return <Building2 {...iconProps} />;
      case 'mobile_money':
        return <Smartphone {...iconProps} />;
      default:
        return <Wallet {...iconProps} />;
    }
  };

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardContent className="p-6">
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className={`rounded-full p-2.5 ${bgColor}`}>
              {renderIcon()}
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">{account.name}</h3>
              <p className="text-sm text-gray-500">{getAccountTypeLabel(account.type)}</p>
            </div>
          </div>
          <Badge variant={account.is_active ? 'default' : 'secondary'}>
            {account.is_active ? 'Active' : 'Inactive'}
          </Badge>
        </div>

        <div className="mb-4">
          <p className="text-sm text-gray-500">Current Balance</p>
          <p className="text-2xl font-bold text-gray-900">{formatCurrency(account.balance)}</p>
        </div>

        {account.type === 'bank' && account.bank_name && (
          <div className="mb-4 text-sm text-gray-600">
            <span className="font-medium">{account.bank_name}</span>
            {account.account_number && (
              <span className="ml-2 text-gray-400">
                ({account.account_number.slice(-4).padStart(account.account_number.length, '*')})
              </span>
            )}
          </div>
        )}

        {account.type === 'mobile_money' && account.mobile_number && (
          <div className="mb-4 text-sm text-gray-600">
            <span className="font-medium">{account.mobile_number}</span>
          </div>
        )}

        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            className="flex-1"
            onClick={() => onViewTransactions(account)}
          >
            <Eye className="h-4 w-4 mr-1" />
            View
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="flex-1"
            onClick={() => onEdit(account)}
          >
            <Pencil className="h-4 w-4 mr-1" />
            Edit
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

/**
 * Main Cash Accounts Page Component
 */
export default function CashAccountsPage() {
  const [accounts, setAccounts] = React.useState<CashAccount[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [formOpen, setFormOpen] = React.useState(false);
  const [selectedAccount, setSelectedAccount] = React.useState<CashAccount | null>(null);
  const [transactionsOpen, setTransactionsOpen] = React.useState(false);
  const [formLoading, setFormLoading] = React.useState(false);
  const [transactions, setTransactions] = React.useState<Transaction[]>([]);
  const [transactionsLoading, setTransactionsLoading] = React.useState(false);

  // Form state
  const [formData, setFormData] = React.useState<AccountPayload>({
    name: '',
    type: 'main_cash',
    currency: 'KES',
    bank_name: '',
    account_number: '',
    mobile_number: '',
    initial_balance: 0,
  });

  // Fetch accounts on mount
  React.useEffect(() => {
    const fetchAccounts = async () => {
      try {
        setLoading(true);
        // In production: const response = await financialAPI.getAccounts();
        // Mock data for development
        const mockAccounts: CashAccount[] = [
          {
            id: 1,
            name: 'Main Cash Register',
            type: 'main_cash',
            balance: 45000,
            currency: 'KES',
            is_active: true,
            created_at: '2026-01-01T00:00:00Z',
            updated_at: '2026-02-19T00:00:00Z',
          },
          {
            id: 2,
            name: 'Petty Cash',
            type: 'petty_cash',
            balance: 5000,
            currency: 'KES',
            is_active: true,
            created_at: '2026-01-01T00:00:00Z',
            updated_at: '2026-02-19T00:00:00Z',
          },
          {
            id: 3,
            name: 'Business Account',
            type: 'bank',
            balance: 125000,
            currency: 'KES',
            bank_name: 'Equity Bank',
            account_number: '1234567890',
            is_active: true,
            created_at: '2026-01-01T00:00:00Z',
            updated_at: '2026-02-19T00:00:00Z',
          },
          {
            id: 4,
            name: 'M-Pesa Business',
            type: 'mobile_money',
            balance: 15000,
            currency: 'KES',
            mobile_number: '0712345678',
            is_active: true,
            created_at: '2026-01-01T00:00:00Z',
            updated_at: '2026-02-19T00:00:00Z',
          },
        ];
        setAccounts(mockAccounts);
      } catch (error) {
        console.error('Failed to fetch accounts:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchAccounts();
  }, []);

  const handleViewTransactions = (account: CashAccount) => {
    setSelectedAccount(account);
    setTransactionsOpen(true);
    fetchAccountTransactions(account);
  };

  const fetchAccountTransactions = async (account: CashAccount) => {
    setTransactionsLoading(true);
    try {
      // In production: const response = await financialAPI.getAccountTransactions(account.id);
      // Mock data for development
      const mockTransactions: Transaction[] = [
        {
          id: 1,
          reference: 'TXN-001',
          account_id: account.id,
          account_name: account.name,
          type: 'deposit',
          amount: 15000,
          balance_after: account.balance,
          description: 'Sales collection',
          created_at: new Date().toISOString(),
        },
        {
          id: 2,
          reference: 'TXN-002',
          account_id: account.id,
          account_name: account.name,
          type: 'withdrawal',
          amount: 5000,
          balance_after: account.balance - 5000,
          description: 'Office supplies',
          created_at: new Date(Date.now() - 86400000).toISOString(),
        },
      ];
      setTransactions(mockTransactions);
    } catch (error) {
      console.error('Failed to fetch transactions:', error);
    } finally {
      setTransactionsLoading(false);
    }
  };

  const handleEdit = (account: CashAccount) => {
    setSelectedAccount(account);
    setFormData({
      name: account.name,
      type: account.type,
      currency: account.currency,
      bank_name: account.bank_name || '',
      account_number: account.account_number || '',
      mobile_number: account.mobile_number || '',
      initial_balance: account.balance,
    });
    setFormOpen(true);
  };

  const handleAddNew = () => {
    setSelectedAccount(null);
    setFormData({
      name: '',
      type: 'main_cash',
      currency: 'KES',
      bank_name: '',
      account_number: '',
      mobile_number: '',
      initial_balance: 0,
    });
    setFormOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormLoading(true);
    try {
      // In production: await financialAPI.createAccount(formData) or financialAPI.updateAccount(id, formData)
      console.log('Submit account:', formData);
      setFormOpen(false);
      // Refresh accounts list (in production)
    } catch (error) {
      console.error('Failed to save account:', error);
    } finally {
      setFormLoading(false);
    }
  };

  // Calculate totals
  const totalBalance = accounts.reduce((sum, acc) => sum + acc.balance, 0);
  const activeAccounts = accounts.filter((acc) => acc.is_active).length;

  if (loading) {
    return (
      <PageWrapper title="Cash Accounts" description="Manage your cash and bank accounts">
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      title="Cash Accounts"
      description="Manage your cash and bank accounts"
      actions={
        <Button onClick={handleAddNew}>
          <Plus className="h-4 w-4 mr-2" />
          Add Account
        </Button>
      }
    >
      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 mb-8">
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Total Balance</p>
            <p className="text-2xl font-bold text-gray-900">{formatCurrency(totalBalance)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Active Accounts</p>
            <p className="text-2xl font-bold text-gray-900">{activeAccounts}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-gray-500">Total Accounts</p>
            <p className="text-2xl font-bold text-gray-900">{accounts.length}</p>
          </CardContent>
        </Card>
      </div>

      {/* Accounts Grid */}
      {accounts.length === 0 ? (
        <Card>
          <CardContent className="py-12">
            <EmptyState
              icon={Wallet}
              title="No accounts yet"
              description="Create your first cash account to start tracking your funds"
              action={
                <Button onClick={handleAddNew}>
                  <Plus className="h-4 w-4 mr-2" />
                  Add Account
                </Button>
              }
            />
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {accounts.map((account) => (
            <AccountCard
              key={account.id}
              account={account}
              onViewTransactions={handleViewTransactions}
              onEdit={handleEdit}
            />
          ))}
        </div>
      )}

      {/* Account Form Dialog */}
      <Dialog
        isOpen={formOpen}
        onClose={() => setFormOpen(false)}
        title={selectedAccount ? 'Edit Account' : 'Add New Account'}
        description={
          selectedAccount
            ? 'Update the account details below.'
            : 'Create a new cash account to track your funds.'
        }
        size="lg"
      >
        <form onSubmit={handleSubmit}>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name">Account Name</Label>
              <Input
                id="name"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="e.g., Main Cash Register"
                required
              />
            </div>

            <div className="grid gap-2">
              <Label htmlFor="type">Account Type</Label>
              <SelectSimple
                options={ACCOUNT_TYPE_OPTIONS}
                value={formData.type}
                onChange={(value) => setFormData({ ...formData, type: value as AccountType })}
                placeholder="Select account type"
              />
            </div>

            {formData.type === 'bank' && (
              <>
                <div className="grid gap-2">
                  <Label htmlFor="bank_name">Bank Name</Label>
                  <Input
                    id="bank_name"
                    value={formData.bank_name}
                    onChange={(e) => setFormData({ ...formData, bank_name: e.target.value })}
                    placeholder="e.g., Equity Bank"
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="account_number">Account Number</Label>
                  <Input
                    id="account_number"
                    value={formData.account_number}
                    onChange={(e) => setFormData({ ...formData, account_number: e.target.value })}
                    placeholder="e.g., 1234567890"
                  />
                </div>
              </>
            )}

            {formData.type === 'mobile_money' && (
              <div className="grid gap-2">
                <Label htmlFor="mobile_number">Mobile Number</Label>
                <Input
                  id="mobile_number"
                  value={formData.mobile_number}
                  onChange={(e) => setFormData({ ...formData, mobile_number: e.target.value })}
                  placeholder="e.g., 0712345678"
                />
              </div>
            )}

            {!selectedAccount && (
              <div className="grid gap-2">
                <Label htmlFor="initial_balance">Initial Balance</Label>
                <Input
                  id="initial_balance"
                  type="number"
                  step="0.01"
                  value={formData.initial_balance}
                  onChange={(e) =>
                    setFormData({ ...formData, initial_balance: parseFloat(e.target.value) || 0 })
                  }
                  placeholder="0.00"
                />
              </div>
            )}
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={formLoading}>
              {formLoading ? 'Saving...' : selectedAccount ? 'Update Account' : 'Create Account'}
            </Button>
          </DialogFooter>
        </form>
      </Dialog>

      {/* Transactions Dialog */}
      <Dialog
        isOpen={transactionsOpen}
        onClose={() => setTransactionsOpen(false)}
        title={`Transactions - ${selectedAccount?.name || ''}`}
        description={
          selectedAccount
            ? `Recent transactions for this account. Current balance: ${formatCurrency(selectedAccount.balance)}`
            : ''
        }
        size="xl"
      >
        <div className="max-h-96 overflow-y-auto">
          {transactionsLoading ? (
            <div className="flex items-center justify-center py-8">
              <div className="h-6 w-6 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
            </div>
          ) : transactions.length === 0 ? (
            <EmptyState
              icon={TrendingUp}
              title="No transactions"
              description="No transactions recorded for this account yet"
            />
          ) : (
            <div className="divide-y divide-gray-100">
              {transactions.map((txn) => (
                <div key={txn.id} className="py-3 flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-900">{txn.description}</p>
                    <p className="text-xs text-gray-500">
                      {new Date(txn.created_at).toLocaleDateString()} - {txn.reference}
                    </p>
                  </div>
                  <div className="text-right">
                    <p
                      className={`font-semibold ${
                        txn.type === 'deposit' || txn.type === 'transfer_in'
                          ? 'text-green-600'
                          : 'text-red-600'
                      }`}
                    >
                      {txn.type === 'deposit' || txn.type === 'transfer_in' ? '+' : '-'}
                      {formatCurrency(Math.abs(txn.amount))}
                    </p>
                    <p className="text-xs text-gray-500">
                      Bal: {formatCurrency(txn.balance_after)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => setTransactionsOpen(false)}>
            Close
          </Button>
        </DialogFooter>
      </Dialog>
    </PageWrapper>
  );
}
