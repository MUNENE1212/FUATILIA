/**
 * Shopping Cart Component
 *
 * Displays the current shopping cart with items, quantity controls,
 * subtotal, tax, discount, and payment options.
 *
 * WHY: The cart is the central component for managing sale transactions,
 * providing real-time updates and easy access to payment processing.
 */

'use client';

import * as React from 'react';
import {
  ShoppingCart,
  Trash2,
  Plus,
  Minus,
  User,
  CreditCard,
  Banknote,
  Smartphone,
  Clock,
  Pause,
  X,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type {
  CartItem,
  CartState,
  PaymentMethod,
  DiscountType,
} from '@/lib/types/sales';
import {
  calculateSubtotal,
  calculateDiscount,
  calculateTax,
  formatCurrency,
} from '@/lib/types/sales';

interface CartProps {
  /** Current cart state */
  cart: CartState;
  /** Callback when item quantity changes */
  onUpdateQuantity: (itemId: string, quantity: number) => void;
  /** Callback when item is removed */
  onRemoveItem: (itemId: string) => void;
  /** Callback when cart is cleared */
  onClearCart: () => void;
  /** Callback when customer is selected */
  onSelectCustomer: () => void;
  /** Callback when customer is removed */
  onRemoveCustomer: () => void;
  /** Callback when payment method changes */
  onChangePaymentMethod: (method: PaymentMethod) => void;
  /** Callback when discount changes */
  onChangeDiscount: (value: number, type: DiscountType) => void;
  /** Callback when hold sale is clicked */
  onHoldSale: () => void;
  /** Callback when complete sale is clicked */
  onCompleteSale: () => void;
  /** Whether sale is being processed */
  isProcessing?: boolean;
  /** Additional CSS classes */
  className?: string;
}

/**
 * Payment method options configuration
 */
const PAYMENT_METHODS: { value: PaymentMethod; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { value: 'cash', label: 'Cash', icon: Banknote },
  { value: 'mpesa', label: 'M-Pesa', icon: Smartphone },
  { value: 'card', label: 'Card', icon: CreditCard },
  { value: 'credit', label: 'Credit', icon: Clock },
];

/**
 * Cart component for the POS system.
 * Features:
 * - Cart items list with quantity controls
 * - Subtotal, tax, discount calculations
 * - Payment method selector
 * - Customer selector
 * - Hold/Resume sale functionality
 * - Complete sale button
 */
export function Cart({
  cart,
  onUpdateQuantity,
  onRemoveItem,
  onClearCart,
  onSelectCustomer,
  onRemoveCustomer,
  onChangePaymentMethod,
  onChangeDiscount,
  onHoldSale,
  onCompleteSale,
  isProcessing = false,
  className,
}: CartProps) {
  // Calculate cart totals
  const subtotal = calculateSubtotal(cart.items);
  const discountAmount = calculateDiscount(
    subtotal,
    cart.discount_value,
    cart.discount_type
  );
  const taxableAmount = subtotal - discountAmount;
  const taxAmount = calculateTax(taxableAmount, cart.tax_rate);
  const total = taxableAmount + taxAmount;

  const itemCount = cart.items.reduce((sum, item) => sum + item.quantity, 0);
  const isEmpty = cart.items.length === 0;

  return (
    <Card className={cn('flex flex-col h-full', className)}>
      {/* Cart Header */}
      <CardHeader className="border-b border-gray-200 px-4 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShoppingCart className="h-5 w-5 text-gray-500" />
            <CardTitle className="text-lg">Cart</CardTitle>
            {itemCount > 0 && (
              <span className="px-2 py-0.5 bg-indigo-100 text-indigo-700 text-xs font-medium rounded-full">
                {itemCount} {itemCount === 1 ? 'item' : 'items'}
              </span>
            )}
          </div>
          {!isEmpty && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onClearCart}
              className="text-red-600 hover:text-red-700 hover:bg-red-50"
            >
              Clear
            </Button>
          )}
        </div>

        {/* Customer Selector */}
        <div className="mt-3">
          {cart.customer ? (
            <div className="flex items-center justify-between p-2 bg-gray-50 rounded-md">
              <div className="flex items-center gap-2">
                <User className="h-4 w-4 text-gray-500" />
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    {cart.customer.name}
                  </p>
                  {cart.customer.phone && (
                    <p className="text-xs text-gray-500">{cart.customer.phone}</p>
                  )}
                </div>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={onRemoveCustomer}
                className="h-8 w-8 text-gray-400 hover:text-red-600"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          ) : (
            <Button
              variant="outline"
              onClick={onSelectCustomer}
              className="w-full justify-start text-gray-600"
            >
              <User className="h-4 w-4 mr-2" />
              Add Customer (for credit sales)
            </Button>
          )}
        </div>
      </CardHeader>

      {/* Cart Items */}
      <CardContent className="flex-1 overflow-y-auto p-0">
        {isEmpty ? (
          <div className="flex flex-col items-center justify-center h-full py-12 px-4 text-center">
            <ShoppingCart className="h-12 w-12 text-gray-300 mb-4" />
            <p className="text-gray-500 font-medium">Cart is empty</p>
            <p className="text-sm text-gray-400 mt-1">
              Click products to add them to cart
            </p>
          </div>
        ) : (
          <ul className="divide-y divide-gray-100">
            {cart.items.map((item) => (
              <CartItemRow
                key={item.id}
                item={item}
                onUpdateQuantity={onUpdateQuantity}
                onRemove={onRemoveItem}
              />
            ))}
          </ul>
        )}
      </CardContent>

      {/* Cart Footer */}
      <div className="border-t border-gray-200 p-4 space-y-4">
        {/* Discount */}
        <div className="flex items-center gap-2">
          <Input
            type="number"
            min="0"
            step="0.01"
            placeholder="Discount"
            value={cart.discount_value || ''}
            onChange={(e) =>
              onChangeDiscount(Number(e.target.value), cart.discount_type)
            }
            className="flex-1"
          />
          <select
            value={cart.discount_type}
            onChange={(e) =>
              onChangeDiscount(
                cart.discount_value,
                e.target.value as DiscountType
              )
            }
            className="h-10 px-3 border border-gray-300 rounded-md text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="percentage">%</option>
            <option value="fixed">KES</option>
          </select>
        </div>

        {/* Totals */}
        <div className="space-y-2 text-sm">
          <div className="flex justify-between text-gray-600">
            <span>Subtotal</span>
            <span>{formatCurrency(subtotal)}</span>
          </div>
          {discountAmount > 0 && (
            <div className="flex justify-between text-green-600">
              <span>Discount</span>
              <span>-{formatCurrency(discountAmount)}</span>
            </div>
          )}
          <div className="flex justify-between text-gray-600">
            <span>Tax ({cart.tax_rate}%)</span>
            <span>{formatCurrency(taxAmount)}</span>
          </div>
          <div className="flex justify-between text-lg font-bold text-gray-900 pt-2 border-t border-gray-200">
            <span>Total</span>
            <span>{formatCurrency(total)}</span>
          </div>
        </div>

        {/* Payment Methods */}
        <div>
          <p className="text-xs font-medium text-gray-500 mb-2">
            Payment Method
          </p>
          <div className="grid grid-cols-4 gap-1">
            {PAYMENT_METHODS.map((method) => {
              const Icon = method.icon;
              const isSelected = cart.payment_method === method.value;
              return (
                <button
                  key={method.value}
                  type="button"
                  onClick={() => onChangePaymentMethod(method.value)}
                  className={cn(
                    'flex flex-col items-center gap-1 p-2 rounded-md text-xs font-medium transition-colors',
                    isSelected
                      ? 'bg-indigo-100 text-indigo-700 border-2 border-indigo-500'
                      : 'bg-gray-50 text-gray-600 border-2 border-transparent hover:bg-gray-100'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {method.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Action Buttons */}
        <div className="grid grid-cols-2 gap-2">
          <Button
            variant="outline"
            onClick={onHoldSale}
            disabled={isEmpty || isProcessing}
          >
            <Pause className="h-4 w-4 mr-2" />
            Hold Sale
          </Button>
          <Button
            onClick={onCompleteSale}
            disabled={isEmpty || isProcessing}
            isLoading={isProcessing}
          >
            Pay {formatCurrency(total)}
          </Button>
        </div>
      </div>
    </Card>
  );
}

/**
 * Cart Item Row Component
 * Displays a single cart item with quantity controls
 */
interface CartItemRowProps {
  item: CartItem;
  onUpdateQuantity: (itemId: string, quantity: number) => void;
  onRemove: (itemId: string) => void;
}

function CartItemRow({ item, onUpdateQuantity, onRemove }: CartItemRowProps) {
  const handleIncrement = () => {
    onUpdateQuantity(item.id, item.quantity + 1);
  };

  const handleDecrement = () => {
    if (item.quantity > 1) {
      onUpdateQuantity(item.id, item.quantity - 1);
    } else {
      onRemove(item.id);
    }
  };

  return (
    <li className="p-3 hover:bg-gray-50 transition-colors">
      <div className="flex items-start gap-3">
        {/* Product Info */}
        <div className="flex-1 min-w-0">
          <p className="font-medium text-gray-900 text-sm line-clamp-2">
            {item.product.name}
          </p>
          <p className="text-xs text-gray-500 mt-0.5">
            {formatCurrency(item.unit_price)} each
          </p>
        </div>

        {/* Quantity Controls */}
        <div className="flex items-center gap-1">
          <Button
            variant="outline"
            size="icon"
            onClick={handleDecrement}
            className="h-7 w-7"
          >
            {item.quantity === 1 ? (
              <Trash2 className="h-3 w-3 text-red-500" />
            ) : (
              <Minus className="h-3 w-3" />
            )}
          </Button>
          <span className="w-8 text-center text-sm font-medium">
            {item.quantity}
          </span>
          <Button
            variant="outline"
            size="icon"
            onClick={handleIncrement}
            className="h-7 w-7"
          >
            <Plus className="h-3 w-3" />
          </Button>
        </div>

        {/* Item Total */}
        <div className="text-right min-w-[70px]">
          <p className="font-semibold text-gray-900">
            {formatCurrency(item.total)}
          </p>
        </div>
      </div>
    </li>
  );
}

export default Cart;
