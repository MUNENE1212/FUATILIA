/**
 * Customer Detail Page
 *
 * Displays detailed customer information including profile, credit balance,
 * purchase history, payment history, and quick actions.
 *
 * WHY: A comprehensive customer detail view enables staff to understand
 * customer relationships and manage credit accounts effectively.
 */

'use client';

import * as React from 'react';
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { customersAPI } from '@/lib/api-client';
import type {
  Customer,
  CustomerHistory,
  CustomerPurchaseItem,
  CustomerPaymentItem,
} from '@/lib/types/customers';
import {
  getCreditStatus,
  getCreditStatusLabel,
  getCreditStatusVariant,
  getCustomerStatusLabel,
  getCustomerStatusVariant,
  formatPhoneNumber,
} from '@/lib/types/customers';
import { formatCurrency } from '@/lib/types/sales';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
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
import {
  Dialog,
  DialogFooter,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { CustomerForm } from '@/components/customers/customer-form';
import { CustomerStatementComponent } from '@/components/customers/customer-statement';
import {
  ArrowLeft,
  User,
  Phone,
  Mail,
  MapPin,
  Edit,
  ShoppingCart,
  CreditCard,
  FileText,
  DollarSign,
  TrendingUp,
  Clock,
  AlertCircle,
  Plus,
} from 'lucide-react';
import { cn } from '@/lib/utils';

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
 * Format datetime for display
 */
function formatDateTime(dateString: string): string {
  return new Date(dateString).toLocaleString('en-KE', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

/**
 * Payment method badge
 */
function PaymentMethodBadge({ method }: { method: string }) {
  const variants: Record<string, 'default' | 'secondary' | 'success' | 'warning'> = {
    cash: 'success',
    mpesa: 'default',
    card: 'secondary',
    credit: 'warning',
  };

  return (
    <Badge variant={variants[method] || 'secondary'} className="text-xs">
      {method.toUpperCase()}
    </Badge>
  );
}

export default function CustomerDetailPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const customerId = Number(params.id);

  // Modal states
  const [showEditForm, setShowEditForm] = React.useState(false);
  const [showPaymentForm, setShowPaymentForm] = React.useState(false);
  const [showStatement, setShowStatement] = React.useState(false);
  const [paymentAmount, setPaymentAmount] = React.useState('');
  const [paymentMethod, setPaymentMethod] = React.useState('cash');
  const [paymentNotes, setPaymentNotes] = React.useState('');
  const [paymentError, setPaymentError] = React.useState<string | null>(null);

  // Fetch customer details
  const {
    data: customerData,
    isLoading: isLoadingCustomer,
    error: customerError,
  } = useQuery({
    queryKey: ['customer', customerId],
    queryFn: () => customersAPI.getCustomer(customerId),
    enabled: !!customerId,
  });

  // Fetch customer history
  const {
    data: historyData,
    isLoading: isLoadingHistory,
  } = useQuery({
    queryKey: ['customer-history', customerId],
    queryFn: () => customersAPI.getCustomerHistory(customerId),
    enabled: !!customerId,
  });

  const customer: Customer | undefined = customerData?.data;
  const history: CustomerHistory | undefined = historyData?.data;
  const purchases = history?.purchases || [];
  const payments = history?.payments || [];
  const summary = history?.summary;

  // Record payment mutation
  const paymentMutation = useMutation({
    mutationFn: (data: { amount: number; payment_method: string; notes?: string }) =>
      customersAPI.recordPayment(customerId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['customer', customerId] });
      queryClient.invalidateQueries({ queryKey: ['customer-history', customerId] });
      queryClient.invalidateQueries({ queryKey: ['customers'] });
      setShowPaymentForm(false);
      setPaymentAmount('');
      setPaymentNotes('');
      setPaymentError(null);
    },
    onError: (err) => {
      setPaymentError(err instanceof Error ? err.message : 'Failed to record payment');
    },
  });

  // Handle payment submission
  const handlePaymentSubmit = () => {
    const amount = parseFloat(paymentAmount);
    if (isNaN(amount) || amount <= 0) {
      setPaymentError('Please enter a valid payment amount');
      return;
    }

    paymentMutation.mutate({
      amount,
      payment_method: paymentMethod,
      notes: paymentNotes || undefined,
    });
  };

  // Loading state
  if (isLoadingCustomer) {
    return (
      <PageWrapper title="Loading...">
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
        </div>
      </PageWrapper>
    );
  }

  // Error state
  if (customerError || !customer) {
    return (
      <PageWrapper title="Customer Not Found">
        <div className="text-center py-12">
          <AlertCircle className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <h2 className="text-lg font-medium text-gray-900 mb-2">Customer not found</h2>
          <p className="text-gray-500 mb-4">The customer you are looking for does not exist or has been deleted.</p>
          <Button onClick={() => router.push('/customers')}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back to Customers
          </Button>
        </div>
      </PageWrapper>
    );
  }

  const creditStatus = getCreditStatus(customer.credit_balance, customer.credit_limit);

  return (
    <PageWrapper
      title={customer.name}
      description={`Customer since ${formatDate(customer.created_at)}`}
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={() => router.push('/customers')}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
          <Button variant="outline" onClick={() => setShowStatement(true)}>
            <FileText className="h-4 w-4 mr-2" />
            Statement
          </Button>
          <Button onClick={() => setShowEditForm(true)}>
            <Edit className="h-4 w-4 mr-2" />
            Edit
          </Button>
        </div>
      }
    >
      <div className="space-y-6">
        {/* Profile Header */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Customer Info Card */}
          <Card className="lg:col-span-2">
            <CardContent className="pt-6">
              <div className="flex items-start gap-4">
                <div className="h-16 w-16 rounded-full bg-indigo-100 flex items-center justify-center flex-shrink-0">
                  <User className="h-8 w-8 text-indigo-600" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h2 className="text-xl font-semibold text-gray-900">{customer.name}</h2>
                    <Badge variant={customer.type === 'wholesale' ? 'default' : 'secondary'}>
                      {customer.type}
                    </Badge>
                    <Badge variant={getCustomerStatusVariant(customer.status)}>
                      {getCustomerStatusLabel(customer.status)}
                    </Badge>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-4">
                    {customer.phone && (
                      <div className="flex items-center gap-2 text-gray-600">
                        <Phone className="h-4 w-4 text-gray-400" />
                        <span>{formatPhoneNumber(customer.phone)}</span>
                      </div>
                    )}
                    {customer.email && (
                      <div className="flex items-center gap-2 text-gray-600">
                        <Mail className="h-4 w-4 text-gray-400" />
                        <span>{customer.email}</span>
                      </div>
                    )}
                    {customer.address && (
                      <div className="flex items-center gap-2 text-gray-600 sm:col-span-2">
                        <MapPin className="h-4 w-4 text-gray-400" />
                        <span>{customer.address}</span>
                      </div>
                    )}
                  </div>
                  {customer.notes && (
                    <p className="mt-4 text-sm text-gray-500 italic">
                      &ldquo;{customer.notes}&rdquo;
                    </p>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Credit Balance Card */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base flex items-center gap-2">
                <CreditCard className="h-4 w-4" />
                Credit Account
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div>
                  <p className="text-sm text-gray-500">Outstanding Balance</p>
                  <p className={cn(
                    'text-2xl font-bold',
                    customer.credit_balance > 0 ? 'text-red-600' : 'text-green-600'
                  )}>
                    {formatCurrency(customer.credit_balance)}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Credit Limit</p>
                  <p className="text-lg font-semibold text-gray-900">
                    {customer.credit_limit > 0 ? formatCurrency(customer.credit_limit) : 'No limit set'}
                  </p>
                </div>
                {customer.credit_limit > 0 && (
                  <div>
                    <p className="text-sm text-gray-500 mb-1">Credit Status</p>
                    <Badge variant={getCreditStatusVariant(creditStatus)}>
                      {getCreditStatusLabel(creditStatus)}
                    </Badge>
                    {/* Credit Usage Bar */}
                    <div className="mt-2">
                      <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                        <div
                          className={cn(
                            'h-full transition-all',
                            creditStatus === 'over_limit' ? 'bg-red-500' :
                            creditStatus === 'near_limit' ? 'bg-yellow-500' : 'bg-green-500'
                          )}
                          style={{
                            width: `${Math.min((customer.credit_balance / customer.credit_limit) * 100, 100)}%`,
                          }}
                        />
                      </div>
                      <p className="text-xs text-gray-500 mt-1">
                        {((customer.credit_balance / customer.credit_limit) * 100).toFixed(0)}% of limit used
                      </p>
                    </div>
                  </div>
                )}
                {customer.credit_balance > 0 && (
                  <Button
                    className="w-full"
                    onClick={() => setShowPaymentForm(true)}
                  >
                    <Plus className="h-4 w-4 mr-2" />
                    Record Payment
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Summary Stats */}
        {summary && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <Card>
              <CardContent className="pt-4">
                <div className="flex items-center gap-2">
                  <DollarSign className="h-5 w-5 text-gray-400" />
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Total Purchases</p>
                    <p className="text-lg font-semibold text-gray-900">
                      {formatCurrency(summary.total_purchases)}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-4">
                <div className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-gray-400" />
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Total Paid</p>
                    <p className="text-lg font-semibold text-green-600">
                      {formatCurrency(summary.total_paid)}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-4">
                <div className="flex items-center gap-2">
                  <CreditCard className="h-5 w-5 text-gray-400" />
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Total Credit</p>
                    <p className="text-lg font-semibold text-red-600">
                      {formatCurrency(summary.total_credit)}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-4">
                <div className="flex items-center gap-2">
                  <Clock className="h-5 w-5 text-gray-400" />
                  <div>
                    <p className="text-xs text-gray-500 uppercase">Last Purchase</p>
                    <p className="text-sm font-semibold text-gray-900">
                      {summary.last_purchase_date ? formatDate(summary.last_purchase_date) : 'N/A'}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Quick Actions */}
        <Card>
          <CardContent className="pt-4">
            <div className="flex flex-wrap gap-3">
              <Link
                href={`/sales/pos?customer=${customer.id}`}
                className="inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 h-10 px-4 py-2"
              >
                <ShoppingCart className="h-4 w-4 mr-2" />
                New Sale
              </Link>
              {customer.credit_balance > 0 && (
                <Button variant="outline" onClick={() => setShowPaymentForm(true)}>
                  <DollarSign className="h-4 w-4 mr-2" />
                  Record Payment
                </Button>
              )}
              <Button variant="outline" onClick={() => setShowStatement(true)}>
                <FileText className="h-4 w-4 mr-2" />
                View Statement
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Purchase History */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <ShoppingCart className="h-4 w-4" />
              Purchase History
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Reference</TableHead>
                  <TableHead>Items</TableHead>
                  <TableHead>Total</TableHead>
                  <TableHead>Payment</TableHead>
                  <TableHead>Paid</TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {isLoadingHistory ? (
                  <TableLoading colSpan={7} />
                ) : purchases.length === 0 ? (
                  <TableEmpty
                    message="No purchases yet"
                    description="This customer has not made any purchases"
                    colSpan={7}
                  />
                ) : (
                  purchases.slice(0, 10).map((purchase: CustomerPurchaseItem) => (
                    <TableRow key={purchase.sale_id}>
                      <TableCell className="whitespace-nowrap">
                        {formatDateTime(purchase.date)}
                      </TableCell>
                      <TableCell className="font-mono text-sm">
                        {purchase.reference_number}
                      </TableCell>
                      <TableCell>{purchase.items_count} items</TableCell>
                      <TableCell className="font-medium">
                        {formatCurrency(purchase.total)}
                      </TableCell>
                      <TableCell>
                        <PaymentMethodBadge method={purchase.payment_method} />
                      </TableCell>
                      <TableCell>
                        <span className="text-green-600">{formatCurrency(purchase.amount_paid)}</span>
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant={purchase.status === 'completed' ? 'success' : 'secondary'}
                          className="text-xs"
                        >
                          {purchase.status}
                        </Badge>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        {/* Payment History */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <DollarSign className="h-4 w-4" />
              Payment History
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Reference</TableHead>
                  <TableHead>Method</TableHead>
                  <TableHead>Amount</TableHead>
                  <TableHead>Balance Before</TableHead>
                  <TableHead>Balance After</TableHead>
                  <TableHead>Recorded By</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {isLoadingHistory ? (
                  <TableLoading colSpan={7} />
                ) : payments.length === 0 ? (
                  <TableEmpty
                    message="No payments yet"
                    description="No payment records found for this customer"
                    colSpan={7}
                  />
                ) : (
                  payments.slice(0, 10).map((payment: CustomerPaymentItem) => (
                    <TableRow key={payment.payment_id}>
                      <TableCell className="whitespace-nowrap">
                        {formatDateTime(payment.date)}
                      </TableCell>
                      <TableCell className="font-mono text-sm">
                        {payment.reference}
                      </TableCell>
                      <TableCell>
                        <PaymentMethodBadge method={payment.payment_method} />
                      </TableCell>
                      <TableCell className="font-medium text-green-600">
                        {formatCurrency(payment.amount)}
                      </TableCell>
                      <TableCell>{formatCurrency(payment.balance_before)}</TableCell>
                      <TableCell>{formatCurrency(payment.balance_after)}</TableCell>
                      <TableCell>{payment.recorded_by || '-'}</TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>

      {/* Edit Customer Modal */}
      <CustomerForm
        customer={customer}
        isOpen={showEditForm}
        onClose={() => setShowEditForm(false)}
        onSuccess={() => {
          setShowEditForm(false);
          queryClient.invalidateQueries({ queryKey: ['customer', customerId] });
        }}
      />

      {/* Record Payment Modal */}
      <Dialog
        isOpen={showPaymentForm}
        onClose={() => {
          setShowPaymentForm(false);
          setPaymentError(null);
        }}
        title="Record Payment"
        description={`Record a payment from ${customer.name}`}
        size="sm"
      >
        <div className="space-y-4">
          {/* Current Balance Display */}
          <div className="bg-gray-50 rounded-md p-3">
            <p className="text-sm text-gray-500">Current Outstanding Balance</p>
            <p className="text-xl font-bold text-red-600">
              {formatCurrency(customer.credit_balance)}
            </p>
          </div>

          {paymentError && (
            <Alert variant="error">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{paymentError}</AlertDescription>
            </Alert>
          )}

          {/* Payment Amount */}
          <div>
            <Label htmlFor="payment-amount">Payment Amount (KES) *</Label>
            <Input
              id="payment-amount"
              type="number"
              min="0"
              max={customer.credit_balance}
              step="0.01"
              value={paymentAmount}
              onChange={(e) => setPaymentAmount(e.target.value)}
              placeholder="Enter amount"
            />
          </div>

          {/* Payment Method */}
          <div>
            <Label htmlFor="payment-method">Payment Method</Label>
            <select
              id="payment-method"
              value={paymentMethod}
              onChange={(e) => setPaymentMethod(e.target.value)}
              className="w-full h-10 px-3 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="cash">Cash</option>
              <option value="mpesa">M-Pesa</option>
              <option value="card">Card</option>
              <option value="bank">Bank Transfer</option>
            </select>
          </div>

          {/* Notes */}
          <div>
            <Label htmlFor="payment-notes">Notes (Optional)</Label>
            <Input
              id="payment-notes"
              value={paymentNotes}
              onChange={(e) => setPaymentNotes(e.target.value)}
              placeholder="Any additional notes..."
            />
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowPaymentForm(false);
                setPaymentError(null);
              }}
            >
              Cancel
            </Button>
            <Button
              onClick={handlePaymentSubmit}
              isLoading={paymentMutation.isPending}
            >
              Record Payment
            </Button>
          </DialogFooter>
        </div>
      </Dialog>

      {/* Statement Modal */}
      <Dialog
        isOpen={showStatement}
        onClose={() => setShowStatement(false)}
        title="Customer Statement"
        size="full"
      >
        <CustomerStatementComponent
          customer={customer}
          inModal
          onPrint={() => setShowStatement(false)}
        />
      </Dialog>
    </PageWrapper>
  );
}
