/**
 * Payment Modal Component
 *
 * Modal dialog for processing payments in the POS system.
 * Supports multiple payment methods: Cash, M-Pesa, Card, and Credit.
 *
 * WHY: A dedicated payment modal provides a focused interface for
 * completing transactions with appropriate inputs for each payment type.
 */

'use client';

import * as React from 'react';
import {
  X,
  Banknote,
  Smartphone,
  CreditCard,
  Clock,
  CheckCircle,
  AlertCircle,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { PaymentMethod, PaymentDetails, Customer } from '@/lib/types/sales';
import { formatCurrency, calculateChange } from '@/lib/types/sales';

interface PaymentModalProps {
  /** Whether the modal is open */
  isOpen: boolean;
  /** Callback when modal is closed */
  onClose: () => void;
  /** Total amount to pay */
  total: number;
  /** Currently selected payment method */
  paymentMethod: PaymentMethod;
  /** Callback when payment method changes */
  onPaymentMethodChange: (method: PaymentMethod) => void;
  /** Customer for credit sales (required for credit method) */
  customer?: Customer;
  /** Callback when payment is confirmed */
  onConfirmPayment: (paymentDetails: PaymentDetails) => Promise<void>;
  /** Whether payment is processing */
  isProcessing?: boolean;
  /** Additional CSS classes */
  className?: string;
}

/**
 * Payment method options configuration
 */
const PAYMENT_METHOD_CONFIG: {
  value: PaymentMethod;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  description: string;
}[] = [
  {
    value: 'cash',
    label: 'Cash',
    icon: Banknote,
    description: 'Accept cash payment',
  },
  {
    value: 'mpesa',
    label: 'M-Pesa',
    icon: Smartphone,
    description: 'Mobile money payment',
  },
  {
    value: 'card',
    label: 'Card',
    icon: CreditCard,
    description: 'Credit/Debit card',
  },
  {
    value: 'credit',
    label: 'Credit',
    icon: Clock,
    description: 'Customer credit account',
  },
];

/**
 * PaymentModal component for processing POS payments.
 * Features:
 * - Payment method selection
 * - Cash: Amount tendered input, change calculation
 * - M-Pesa: Phone number input, STK push initiation
 * - Card: Transaction reference input
 * - Credit: Customer validation
 */
export function PaymentModal({
  isOpen,
  onClose,
  total,
  paymentMethod,
  onPaymentMethodChange,
  customer,
  onConfirmPayment,
  isProcessing = false,
  className,
}: PaymentModalProps) {
  // Form state
  const [amountTendered, setAmountTendered] = React.useState<string>('');
  const [mpesaPhone, setMpesaPhone] = React.useState<string>('');
  const [cardReference, setCardReference] = React.useState<string>('');
  const [error, setError] = React.useState<string | null>(null);

  // Calculate change for cash payments
  const numericAmountTendered = parseFloat(amountTendered) || 0;
  const change = calculateChange(total, numericAmountTendered);
  const isCashSufficient = paymentMethod !== 'cash' || numericAmountTendered >= total;

  // Reset form when modal opens
  React.useEffect(() => {
    if (isOpen) {
      setAmountTendered('');
      setMpesaPhone('');
      setCardReference('');
      setError(null);
    }
  }, [isOpen]);

  // Validate credit sales have customer
  React.useEffect(() => {
    if (paymentMethod === 'credit' && !customer) {
      setError('Please select a customer for credit sales');
    } else {
      setError(null);
    }
  }, [paymentMethod, customer]);

  // Quick cash amounts
  const quickCashAmounts = [
    total,
    Math.ceil(total / 100) * 100,
    Math.ceil(total / 500) * 500,
    Math.ceil(total / 1000) * 1000,
  ].filter((v, i, a) => a.indexOf(v) === i && v >= total);

  const handleQuickAmount = (amount: number) => {
    setAmountTendered(amount.toString());
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validate based on payment method
    if (paymentMethod === 'cash' && numericAmountTendered < total) {
      setError('Amount tendered must be at least the total amount');
      return;
    }

    if (paymentMethod === 'mpesa' && !mpesaPhone) {
      setError('Please enter M-Pesa phone number');
      return;
    }

    if (paymentMethod === 'credit' && !customer) {
      setError('Please select a customer for credit sales');
      return;
    }

    // Prepare payment details
    const paymentDetails: PaymentDetails = {
      method: paymentMethod,
      customer_id: customer?.id,
    };

    if (paymentMethod === 'cash') {
      paymentDetails.amount_tendered = numericAmountTendered;
      paymentDetails.change = change;
    } else if (paymentMethod === 'mpesa') {
      paymentDetails.mpesa_phone = mpesaPhone;
    } else if (paymentMethod === 'card') {
      paymentDetails.card_reference = cardReference;
    }

    try {
      await onConfirmPayment(paymentDetails);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Payment failed. Please try again.');
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/50 transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Modal */}
      <div className="flex min-h-full items-center justify-center p-4">
        <Card
          className={cn(
            'relative w-full max-w-lg bg-white shadow-xl',
            className
          )}
        >
          {/* Header */}
          <CardHeader className="border-b border-gray-200">
            <div className="flex items-center justify-between">
              <CardTitle className="text-xl">Complete Payment</CardTitle>
              <Button
                variant="ghost"
                size="icon"
                onClick={onClose}
                disabled={isProcessing}
              >
                <X className="h-5 w-5" />
              </Button>
            </div>
          </CardHeader>

          {/* Content */}
          <CardContent className="p-6">
            <form onSubmit={handleSubmit} className="space-y-6">
              {/* Total Amount */}
              <div className="text-center py-4 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-500">Total Amount</p>
                <p className="text-3xl font-bold text-gray-900">
                  {formatCurrency(total)}
                </p>
              </div>

              {/* Payment Method Selection */}
              <div>
                <p className="text-sm font-medium text-gray-700 mb-3">
                  Payment Method
                </p>
                <div className="grid grid-cols-2 gap-2">
                  {PAYMENT_METHOD_CONFIG.map((method) => {
                    const Icon = method.icon;
                    const isSelected = paymentMethod === method.value;
                    const isDisabled = method.value === 'credit' && !customer;

                    return (
                      <button
                        key={method.value}
                        type="button"
                        onClick={() => onPaymentMethodChange(method.value)}
                        disabled={isDisabled}
                        className={cn(
                          'flex items-center gap-3 p-3 rounded-lg border-2 text-left transition-colors',
                          isSelected
                            ? 'border-indigo-500 bg-indigo-50'
                            : 'border-gray-200 hover:border-gray-300',
                          isDisabled && 'opacity-50 cursor-not-allowed'
                        )}
                      >
                        <Icon
                          className={cn(
                            'h-5 w-5',
                            isSelected ? 'text-indigo-600' : 'text-gray-400'
                          )}
                        />
                        <div>
                          <p
                            className={cn(
                              'font-medium text-sm',
                              isSelected ? 'text-indigo-900' : 'text-gray-900'
                            )}
                          >
                            {method.label}
                          </p>
                          <p className="text-xs text-gray-500">
                            {method.description}
                          </p>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Payment Method Specific Inputs */}
              {paymentMethod === 'cash' && (
                <div className="space-y-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Amount Tendered
                    </label>
                    <Input
                      type="number"
                      min={total}
                      step="0.01"
                      value={amountTendered}
                      onChange={(e) => setAmountTendered(e.target.value)}
                      placeholder={`Enter amount (min: ${formatCurrency(total)})`}
                      className="text-lg"
                      autoFocus
                    />
                  </div>

                  {/* Quick Amount Buttons */}
                  <div className="flex flex-wrap gap-2">
                    {quickCashAmounts.slice(0, 4).map((amount) => (
                      <Button
                        key={amount}
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => handleQuickAmount(amount)}
                      >
                        {formatCurrency(amount)}
                      </Button>
                    ))}
                  </div>

                  {/* Change Display */}
                  {numericAmountTendered >= total && (
                    <div className="flex items-center justify-between p-3 bg-green-50 border border-green-200 rounded-lg">
                      <span className="text-sm font-medium text-green-800">
                        Change
                      </span>
                      <span className="text-lg font-bold text-green-700">
                        {formatCurrency(change)}
                      </span>
                    </div>
                  )}
                </div>
              )}

              {paymentMethod === 'mpesa' && (
                <div className="space-y-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      M-Pesa Phone Number
                    </label>
                    <Input
                      type="tel"
                      value={mpesaPhone}
                      onChange={(e) => setMpesaPhone(e.target.value)}
                      placeholder="e.g., 0712345678"
                      className="text-lg"
                      autoFocus
                    />
                    <p className="mt-1 text-xs text-gray-500">
                      Enter the customer&apos;s M-Pesa number to receive STK push
                    </p>
                  </div>
                </div>
              )}

              {paymentMethod === 'card' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Card Reference (Optional)
                  </label>
                  <Input
                    type="text"
                    value={cardReference}
                    onChange={(e) => setCardReference(e.target.value)}
                    placeholder="Enter card transaction reference"
                    className="text-lg"
                  />
                </div>
              )}

              {paymentMethod === 'credit' && (
                <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                  <p className="text-sm text-yellow-800">
                    <strong>Credit Sale:</strong> This sale will be added to{' '}
                    {customer?.name}&apos;s account balance.
                  </p>
                </div>
              )}

              {/* Error Message */}
              {error && (
                <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  {error}
                </div>
              )}

              {/* Submit Button */}
              <div className="flex gap-3 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={onClose}
                  disabled={isProcessing}
                  className="flex-1"
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  disabled={!isCashSufficient || isProcessing}
                  isLoading={isProcessing}
                  className="flex-1"
                >
                  {isProcessing ? (
                    'Processing...'
                  ) : (
                    <>
                      <CheckCircle className="h-4 w-4 mr-2" />
                      Confirm Payment
                    </>
                  )}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default PaymentModal;
