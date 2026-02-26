/**
 * Customer Select Component
 *
 * A searchable dropdown component for selecting customers in POS
 * and other forms. Includes credit status indicators and quick add functionality.
 *
 * WHY: Provides a consistent, user-friendly way to select customers
 * across the application with instant feedback on credit status.
 */

'use client';

import * as React from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { customersAPI } from '@/lib/api-client';
import type { Customer, CreditStatus } from '@/lib/types/customers';
import {
  getCreditStatus,
  getCreditStatusVariant,
  formatPhoneNumber,
} from '@/lib/types/customers';
import { formatCurrency } from '@/lib/types/sales';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { CustomerForm } from './customer-form';
import {
  Search,
  User,
  Plus,
  X,
  CreditCard,
  Loader2,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface CustomerSelectProps {
  /** Currently selected customer */
  value?: Customer | null;
  /** Callback when customer is selected */
  onChange: (customer: Customer | null) => void;
  /** Placeholder text */
  placeholder?: string;
  /** Whether the select is disabled */
  disabled?: boolean;
  /** Additional class names */
  className?: string;
  /** Show credit balance indicator */
  showCreditStatus?: boolean;
  /** Focus the input on mount */
  autoFocus?: boolean;
}

/**
 * Credit status badge component
 */
function CreditStatusBadge({ status, balance, limit }: {
  status: CreditStatus;
  balance: number;
  limit: number;
}) {
  const variant = getCreditStatusVariant(status);
  const balanceText = limit > 0
    ? `${formatCurrency(balance)} / ${formatCurrency(limit)}`
    : 'No credit';

  return (
    <Badge variant={variant} className="text-xs">
      <CreditCard className="h-3 w-3 mr-1" />
      {balanceText}
    </Badge>
  );
}

/**
 * Customer Select component for selecting customers.
 */
export function CustomerSelect({
  value,
  onChange,
  placeholder = 'Select customer...',
  disabled = false,
  className,
  showCreditStatus = true,
  autoFocus = false,
}: CustomerSelectProps) {
  const queryClient = useQueryClient();
  const [isOpen, setIsOpen] = React.useState(false);
  const [search, setSearch] = React.useState('');
  const [showAddForm, setShowAddForm] = React.useState(false);
  const inputRef = React.useRef<HTMLInputElement>(null);
  const dropdownRef = React.useRef<HTMLDivElement>(null);

  // Search customers query
  const { data: customersData, isLoading, isFetching } = useQuery({
    queryKey: ['customers', 'search', search],
    queryFn: () => {
      if (search.length < 2) {
        return customersAPI.getCustomers({ per_page: 10, is_active: true });
      }
      return customersAPI.searchCustomers(search);
    },
    enabled: isOpen,
    staleTime: 30000, // 30 seconds
  });

  const customers = customersData?.data || [];

  // Filter out inactive customers
  const activeCustomers = customers.filter((c: Customer) => c.is_active);

  // Handle click outside to close dropdown
  React.useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node) &&
        inputRef.current &&
        !inputRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Focus input on mount if autoFocus
  React.useEffect(() => {
    if (autoFocus && inputRef.current) {
      inputRef.current.focus();
    }
  }, [autoFocus]);

  // Handle customer selection
  const handleSelect = (customer: Customer) => {
    onChange(customer);
    setIsOpen(false);
    setSearch('');
  };

  // Handle clear selection
  const handleClear = () => {
    onChange(null);
    setSearch('');
    inputRef.current?.focus();
  };

  // Handle new customer created
  const handleCustomerCreated = (customer: Customer) => {
    queryClient.invalidateQueries({ queryKey: ['customers'] });
    onChange(customer);
    setShowAddForm(false);
    setIsOpen(false);
    setSearch('');
  };

  return (
    <div className={cn('relative', className)}>
      {/* Input/Trigger */}
      <div className="relative">
        {value ? (
          // Selected customer display
          <div
            className={cn(
              'flex items-center justify-between gap-2 w-full px-3 py-2',
              'border border-gray-300 rounded-md bg-gray-50',
              disabled && 'opacity-50 cursor-not-allowed'
            )}
          >
            <div className="flex items-center gap-2 flex-1 min-w-0">
              <div className="h-8 w-8 rounded-full bg-indigo-100 flex items-center justify-center flex-shrink-0">
                <User className="h-4 w-4 text-indigo-600" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="font-medium text-gray-900 truncate">{value.name}</p>
                <div className="flex items-center gap-2 text-xs text-gray-500">
                  {value.phone && (
                    <span className="truncate">{formatPhoneNumber(value.phone)}</span>
                  )}
                  {showCreditStatus && value.credit_limit > 0 && (
                    <CreditStatusBadge
                      status={getCreditStatus(value.credit_balance, value.credit_limit)}
                      balance={value.credit_balance}
                      limit={value.credit_limit}
                    />
                  )}
                </div>
              </div>
            </div>
            {!disabled && (
              <button
                type="button"
                onClick={handleClear}
                className="p-1 hover:bg-gray-200 rounded"
              >
                <X className="h-4 w-4 text-gray-500" />
              </button>
            )}
          </div>
        ) : (
          // Search input
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <Input
              ref={inputRef}
              placeholder={placeholder}
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setIsOpen(true);
              }}
              onFocus={() => setIsOpen(true)}
              disabled={disabled}
              className="pl-10"
            />
          </div>
        )}
      </div>

      {/* Dropdown */}
      {isOpen && !value && (
        <div
          ref={dropdownRef}
          className={cn(
            'absolute z-50 w-full mt-1 bg-white rounded-md shadow-lg border border-gray-200',
            'max-h-80 overflow-auto'
          )}
        >
          {/* Loading state */}
          {(isLoading || isFetching) && search.length >= 2 && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-5 w-5 animate-spin text-gray-400" />
              <span className="ml-2 text-gray-500">Searching...</span>
            </div>
          )}

          {/* Results */}
          {!isLoading && activeCustomers.length > 0 && (
            <ul className="py-1">
              {activeCustomers.map((customer: Customer) => {
                const creditStatus = getCreditStatus(customer.credit_balance, customer.credit_limit);
                return (
                  <li key={customer.id}>
                    <button
                      type="button"
                      className={cn(
                        'w-full px-3 py-2 text-left hover:bg-gray-50',
                        'flex items-start gap-3'
                      )}
                      onClick={() => handleSelect(customer)}
                    >
                      <div className="h-10 w-10 rounded-full bg-gray-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                        <User className="h-5 w-5 text-gray-500" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between">
                          <p className="font-medium text-gray-900 truncate">
                            {customer.name}
                          </p>
                          {showCreditStatus && customer.credit_limit > 0 && (
                            <Badge
                              variant={getCreditStatusVariant(creditStatus)}
                              className="text-xs"
                            >
                              {formatCurrency(customer.credit_balance)}
                            </Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-2 mt-1 text-sm text-gray-500">
                          {customer.phone && (
                            <span>{formatPhoneNumber(customer.phone)}</span>
                          )}
                          {customer.email && (
                            <span className="truncate">{customer.email}</span>
                          )}
                        </div>
                        {showCreditStatus && customer.credit_limit > 0 && (
                          <p className="text-xs text-gray-400 mt-1">
                            Limit: {formatCurrency(customer.credit_limit)}
                          </p>
                        )}
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}

          {/* Empty state */}
          {!isLoading && search.length >= 2 && activeCustomers.length === 0 && (
            <div className="py-8 text-center">
              <User className="h-8 w-8 text-gray-300 mx-auto mb-2" />
              <p className="text-gray-500">No customers found</p>
              <p className="text-sm text-gray-400 mt-1">
                Try a different search or add a new customer
              </p>
            </div>
          )}

          {/* Quick add button */}
          <div className="border-t border-gray-200 p-2">
            <Button
              variant="outline"
              className="w-full"
              onClick={() => setShowAddForm(true)}
            >
              <Plus className="h-4 w-4 mr-2" />
              Add New Customer
            </Button>
          </div>
        </div>
      )}

      {/* Add Customer Modal */}
      <CustomerForm
        isOpen={showAddForm}
        onClose={() => setShowAddForm(false)}
        onSuccess={handleCustomerCreated}
      />
    </div>
  );
}

export default CustomerSelect;
