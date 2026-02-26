/**
 * Receipt Preview Component
 *
 * Displays a receipt preview after a completed sale.
 * Provides options to print, email, or start a new sale.
 *
 * WHY: Receipt preview enables quick verification of transaction
 * details and provides convenient options for receipt delivery.
 */

'use client';

import * as React from 'react';
import {
  Printer,
  Mail,
  ShoppingBag,
  CheckCircle,
  Copy,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { Receipt, PaymentMethod } from '@/lib/types/sales';
import { formatCurrency } from '@/lib/types/sales';

interface ReceiptPreviewProps {
  /** Receipt data to display */
  receipt: Receipt;
  /** Callback when print is clicked */
  onPrint: () => void;
  /** Callback when email is clicked */
  onEmail: (email: string) => Promise<void>;
  /** Callback when new sale is started */
  onNewSale: () => void;
  /** Whether email is being sent */
  isEmailSending?: boolean;
  /** Additional CSS classes */
  className?: string;
}

/**
 * ReceiptPreview component for displaying completed sale receipts.
 * Features:
 * - Sale summary with items, totals
 * - Print receipt option
 * - Email receipt option
 * - Copy reference number
 * - Start new sale button
 */
export function ReceiptPreview({
  receipt,
  onPrint,
  onEmail,
  onNewSale,
  isEmailSending = false,
  className,
}: ReceiptPreviewProps) {
  const [email, setEmail] = React.useState('');
  const [emailSent, setEmailSent] = React.useState(false);
  const [copied, setCopied] = React.useState(false);

  const handleEmailSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (email) {
      await onEmail(email);
      setEmailSent(true);
    }
  };

  const handleCopyReference = async () => {
    try {
      await navigator.clipboard.writeText(receipt.reference_number);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  // Format payment method for display
  const paymentMethodLabel: Record<PaymentMethod, string> = {
    cash: 'Cash',
    mpesa: 'M-Pesa',
    card: 'Card',
    credit: 'Credit',
  };

  return (
    <div className={cn('flex flex-col items-center justify-center min-h-full p-4', className)}>
      {/* Success Icon */}
      <div className="mb-6">
        <div className="rounded-full bg-green-100 p-3">
          <CheckCircle className="h-12 w-12 text-green-600" />
        </div>
      </div>

      {/* Success Message */}
      <div className="text-center mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Payment Successful</h2>
        <p className="text-gray-500 mt-1">Transaction completed successfully</p>
      </div>

      {/* Receipt Card */}
      <Card className="w-full max-w-md mb-6">
        <CardHeader className="border-b border-gray-200 pb-4">
          <div className="text-center">
            <CardTitle className="text-lg">{receipt.business_name}</CardTitle>
            {receipt.business_address && (
              <p className="text-sm text-gray-500 mt-1">
                {receipt.business_address}
              </p>
            )}
            {receipt.business_phone && (
              <p className="text-sm text-gray-500">{receipt.business_phone}</p>
            )}
          </div>
        </CardHeader>

        <CardContent className="p-4 space-y-4">
          {/* Reference Number */}
          <div className="flex items-center justify-between bg-gray-50 p-2 rounded">
            <div>
              <p className="text-xs text-gray-500">Reference</p>
              <p className="font-mono font-medium text-gray-900">
                {receipt.reference_number}
              </p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleCopyReference}
              className="text-gray-500"
            >
              {copied ? (
                <CheckCircle className="h-4 w-4 text-green-600" />
              ) : (
                <Copy className="h-4 w-4" />
              )}
            </Button>
          </div>

          {/* Date and Cashier */}
          <div className="flex justify-between text-sm">
            <span className="text-gray-500">Date</span>
            <span className="text-gray-900">{receipt.sale_date}</span>
          </div>
          {receipt.cashier_name && (
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Cashier</span>
              <span className="text-gray-900">{receipt.cashier_name}</span>
            </div>
          )}
          {receipt.customer_name && (
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Customer</span>
              <span className="text-gray-900">{receipt.customer_name}</span>
            </div>
          )}

          {/* Items */}
          <div className="border-t border-gray-200 pt-4">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-500">
                  <th className="text-left font-medium">Item</th>
                  <th className="text-center font-medium">Qty</th>
                  <th className="text-right font-medium">Amount</th>
                </tr>
              </thead>
              <tbody>
                {receipt.items.map((item, index) => (
                  <tr key={index} className="text-gray-900">
                    <td className="py-2">
                      <span className="line-clamp-1">{item.product.name}</span>
                    </td>
                    <td className="text-center py-2">{item.quantity}</td>
                    <td className="text-right py-2">
                      {formatCurrency(item.total)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Totals */}
          <div className="border-t border-gray-200 pt-4 space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Subtotal</span>
              <span className="text-gray-900">{formatCurrency(receipt.subtotal)}</span>
            </div>
            {receipt.discount > 0 && (
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Discount</span>
                <span className="text-green-600">-{formatCurrency(receipt.discount)}</span>
              </div>
            )}
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Tax</span>
              <span className="text-gray-900">{formatCurrency(receipt.tax)}</span>
            </div>
            <div className="flex justify-between text-lg font-bold border-t border-gray-200 pt-2">
              <span className="text-gray-900">Total</span>
              <span className="text-gray-900">{formatCurrency(receipt.total)}</span>
            </div>
          </div>

          {/* Payment Info */}
          <div className="border-t border-gray-200 pt-4">
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Payment Method</span>
              <span className="text-gray-900 font-medium">
                {paymentMethodLabel[receipt.payment_method]}
              </span>
            </div>
            {receipt.amount_tendered && (
              <>
                <div className="flex justify-between text-sm mt-2">
                  <span className="text-gray-500">Amount Tendered</span>
                  <span className="text-gray-900">
                    {formatCurrency(receipt.amount_tendered)}
                  </span>
                </div>
                {receipt.change && receipt.change > 0 && (
                  <div className="flex justify-between text-sm mt-2">
                    <span className="text-gray-500">Change</span>
                    <span className="text-gray-900 font-medium">
                      {formatCurrency(receipt.change)}
                    </span>
                  </div>
                )}
              </>
            )}
          </div>

          {/* Footer */}
          <div className="border-t border-gray-200 pt-4 text-center">
            <p className="text-sm text-gray-500">Thank you for your business!</p>
          </div>
        </CardContent>
      </Card>

      {/* Action Buttons */}
      <div className="w-full max-w-md space-y-4">
        {/* Print and Email Row */}
        <div className="grid grid-cols-2 gap-3">
          <Button variant="outline" onClick={onPrint}>
            <Printer className="h-4 w-4 mr-2" />
            Print Receipt
          </Button>

          {emailSent ? (
            <Button variant="outline" disabled className="text-green-600">
              <CheckCircle className="h-4 w-4 mr-2" />
              Email Sent
            </Button>
          ) : (
            <form onSubmit={handleEmailSubmit} className="flex gap-2">
              <Input
                type="email"
                placeholder="Email receipt"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="flex-1"
              />
              <Button
                type="submit"
                variant="outline"
                disabled={!email || isEmailSending}
                isLoading={isEmailSending}
              >
                <Mail className="h-4 w-4" />
              </Button>
            </form>
          )}
        </div>

        {/* New Sale Button */}
        <Button onClick={onNewSale} size="lg" className="w-full">
          <ShoppingBag className="h-5 w-5 mr-2" />
          Start New Sale
        </Button>
      </div>

      {/* Keyboard Shortcut Hint */}
      <p className="mt-4 text-xs text-gray-400">
        Press <kbd className="px-1.5 py-0.5 bg-gray-100 rounded text-gray-600">Enter</kbd> to start a new sale
      </p>
    </div>
  );
}

export default ReceiptPreview;
