/**
 * POS (Point of Sale) Page
 *
 * Main POS interface for processing sales transactions.
 * Features a split layout with product grid on the left and cart on the right.
 *
 * WHY: The POS page is the core interface for retail operations,
 * designed for speed and efficiency with touch-friendly controls.
 */

'use client';

import * as React from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { History, Keyboard } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import {
  ProductGrid,
  Cart,
  PaymentModal,
  ReceiptPreview,
} from '@/components/sales';
import { inventoryAPI, customersAPI, salesAPI } from '@/lib/api-client';
import type {
  Product,
  Customer,
  CartItem,
  CartState,
  Receipt,
  PaymentMethod,
  PaymentDetails,
  DiscountType,
  HeldSale,
} from '@/lib/types/sales';
import {
  generateCartItemId,
  calculateSubtotal,
  calculateDiscount,
  calculateTax,
  formatCurrency,
  DEFAULT_CART_STATE,
  generateHeldSaleId,
} from '@/lib/types/sales';

/**
 * Keyboard shortcuts for POS operations
 */
const KEYBOARD_SHORTCUTS = [
  { key: 'F1', action: 'Focus search', description: 'Focus product search' },
  { key: 'F2', action: 'Hold sale', description: 'Hold current sale' },
  { key: 'F3', action: 'Resume held', description: 'Resume held sale' },
  { key: 'F4', action: 'Complete sale', description: 'Complete payment' },
  { key: 'F5', action: 'Clear cart', description: 'Clear cart' },
  { key: 'F6', action: 'Add customer', description: 'Add customer' },
  { key: 'Esc', action: 'Cancel', description: 'Close modal' },
];

export default function POSPage() {
  const queryClient = useQueryClient();

  // State
  const [cart, setCart] = React.useState<CartState>(DEFAULT_CART_STATE);
  const [searchQuery, setSearchQuery] = React.useState('');
  const [selectedCategory, setSelectedCategory] = React.useState<number | null>(null);
  const [isPaymentModalOpen, setIsPaymentModalOpen] = React.useState(false);
  const [isProcessing, setIsProcessing] = React.useState(false);
  const [completedReceipt, setCompletedReceipt] = React.useState<Receipt | null>(null);
  const [heldSales, setHeldSales] = React.useState<HeldSale[]>([]);
  const [showHeldSales, setShowHeldSales] = React.useState(false);
  const [showCustomerSelect, setShowCustomerSelect] = React.useState(false);
  const [showShortcuts, setShowShortcuts] = React.useState(false);

  // Fetch products
  const { data: productsData, isLoading: productsLoading } = useQuery({
    queryKey: ['products', searchQuery, selectedCategory],
    queryFn: () =>
      inventoryAPI.getProducts({
        search: searchQuery || undefined,
        category_id: selectedCategory || undefined,
        is_active: true,
        per_page: 100,
      }),
  });

  // Fetch categories
  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => inventoryAPI.getCategories(),
  });

  // Fetch customers for credit sales
  const { data: customersData } = useQuery({
    queryKey: ['customers'],
    queryFn: () => customersAPI.getCustomers({ per_page: 100 }),
  });

  const products = productsData?.data || [];
  const categories = categoriesData?.data || [];
  const customers = customersData?.data || [];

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

  // Add product to cart
  const handleAddToCart = React.useCallback((product: Product) => {
    setCart((prev) => {
      // Check if item already exists
      const existingIndex = prev.items.findIndex(
        (item) => item.product.id === product.id
      );

      if (existingIndex >= 0) {
        // Update quantity
        const updatedItems = [...prev.items];
        const existingItem = updatedItems[existingIndex];
        updatedItems[existingIndex] = {
          ...existingItem,
          quantity: existingItem.quantity + 1,
          total: existingItem.unit_price * (existingItem.quantity + 1),
        };
        return { ...prev, items: updatedItems };
      }

      // Add new item
      const newItem: CartItem = {
        id: generateCartItemId(),
        product,
        quantity: 1,
        unit_price: product.price,
        total: product.price,
      };

      return { ...prev, items: [...prev.items, newItem] };
    });
  }, []);

  // Update item quantity
  const handleUpdateQuantity = React.useCallback(
    (itemId: string, quantity: number) => {
      setCart((prev) => {
        if (quantity <= 0) {
          return {
            ...prev,
            items: prev.items.filter((item) => item.id !== itemId),
          };
        }

        return {
          ...prev,
          items: prev.items.map((item) =>
            item.id === itemId
              ? { ...item, quantity, total: item.unit_price * quantity }
              : item
          ),
        };
      });
    },
    []
  );

  // Remove item from cart
  const handleRemoveItem = React.useCallback((itemId: string) => {
    setCart((prev) => ({
      ...prev,
      items: prev.items.filter((item) => item.id !== itemId),
    }));
  }, []);

  // Clear cart
  const handleClearCart = React.useCallback(() => {
    setCart(DEFAULT_CART_STATE);
  }, []);

  // Select customer
  const handleSelectCustomer = React.useCallback((customer: Customer) => {
    setCart((prev) => ({ ...prev, customer }));
    setShowCustomerSelect(false);
  }, []);

  // Remove customer
  const handleRemoveCustomer = React.useCallback(() => {
    setCart((prev) => ({ ...prev, customer: undefined }));
  }, []);

  // Change payment method
  const handleChangePaymentMethod = React.useCallback((method: PaymentMethod) => {
    setCart((prev) => ({ ...prev, payment_method: method }));
  }, []);

  // Change discount
  const handleChangeDiscount = React.useCallback(
    (value: number, type: DiscountType) => {
      setCart((prev) => ({ ...prev, discount_value: value, discount_type: type }));
    },
    []
  );

  // Hold sale
  const handleHoldSale = React.useCallback(() => {
    if (cart.items.length === 0) return;

    const heldSale: HeldSale = {
      id: generateHeldSaleId(),
      sale: {
        items: cart.items,
        subtotal,
        tax: taxAmount,
        tax_rate: cart.tax_rate,
        discount: discountAmount,
        discount_type: cart.discount_type,
        discount_value: cart.discount_value,
        total,
        payment: { method: cart.payment_method },
        customer: cart.customer,
        notes: cart.notes,
        status: 'held',
      },
      held_at: new Date().toISOString(),
    };

    setHeldSales((prev) => [...prev, heldSale]);
    handleClearCart();
  }, [cart, subtotal, taxAmount, discountAmount, total, handleClearCart]);

  // Resume held sale
  const handleResumeHeldSale = React.useCallback(
    (heldSale: HeldSale) => {
      setCart({
        items: heldSale.sale.items,
        customer: heldSale.sale.customer,
        payment_method: heldSale.sale.payment.method,
        discount_value: heldSale.sale.discount_value || 0,
        discount_type: heldSale.sale.discount_type || 'percentage',
        tax_rate: heldSale.sale.tax_rate,
        notes: heldSale.sale.notes || '',
      });
      setHeldSales((prev) => prev.filter((hs) => hs.id !== heldSale.id));
      setShowHeldSales(false);
    },
    []
  );

  // Complete sale - open payment modal
  const handleCompleteSale = React.useCallback(() => {
    if (cart.items.length === 0) return;
    setIsPaymentModalOpen(true);
  }, [cart.items.length]);

  // Process payment
  const handleConfirmPayment = React.useCallback(
    async (paymentDetails: PaymentDetails) => {
      setIsProcessing(true);

      try {
        // Create sale
        const saleData = {
          items: cart.items.map((item) => ({
            product_id: item.product.id,
            quantity: item.quantity,
            unit_price: item.unit_price,
            total: item.total,
          })),
          subtotal,
          tax: taxAmount,
          discount: discountAmount,
          total,
          payment_method: cart.payment_method,
          customer_id: cart.customer?.id,
          ...paymentDetails,
        };

        const response = await salesAPI.createSale(saleData);
        const sale = response.data;

        // Complete the sale
        await salesAPI.completeSale(sale.id, paymentDetails);

        // Generate receipt
        const receipt: Receipt = {
          reference_number: sale.reference_number || `SALE-${sale.id}`,
          business_name: 'SmartBiz Store',
          business_address: '123 Business Street',
          business_phone: '+254 700 000 000',
          items: cart.items,
          subtotal,
          tax: taxAmount,
          discount: discountAmount,
          total,
          payment_method: cart.payment_method,
          amount_tendered: paymentDetails.amount_tendered,
          change: paymentDetails.change,
          customer_name: cart.customer?.name,
          sale_date: new Date().toLocaleString(),
        };

        setCompletedReceipt(receipt);
        setIsPaymentModalOpen(false);

        // Invalidate relevant queries
        queryClient.invalidateQueries({ queryKey: ['products'] });
      } catch (error) {
        console.error('Payment failed:', error);
        throw error;
      } finally {
        setIsProcessing(false);
      }
    },
    [cart, subtotal, taxAmount, discountAmount, total, queryClient]
  );

  // Print receipt
  const handlePrintReceipt = React.useCallback(() => {
    if (!completedReceipt) return;

    // Create printable content
    const printWindow = window.open('', '_blank');
    if (printWindow) {
      printWindow.document.write(`
        <html>
          <head>
            <title>Receipt - ${completedReceipt.reference_number}</title>
            <style>
              body { font-family: monospace; padding: 20px; max-width: 300px; margin: 0 auto; }
              .header { text-align: center; margin-bottom: 20px; }
              .divider { border-top: 1px dashed #000; margin: 10px 0; }
              .row { display: flex; justify-content: space-between; margin: 5px 0; }
              .total { font-weight: bold; font-size: 1.2em; }
              .footer { text-align: center; margin-top: 20px; }
            </style>
          </head>
          <body>
            <div class="header">
              <h2>${completedReceipt.business_name}</h2>
              <p>${completedReceipt.business_address || ''}</p>
              <p>${completedReceipt.business_phone || ''}</p>
            </div>
            <div class="divider"></div>
            <p>Ref: ${completedReceipt.reference_number}</p>
            <p>Date: ${completedReceipt.sale_date}</p>
            <div class="divider"></div>
            ${completedReceipt.items
              .map(
                (item) =>
                  `<div class="row"><span>${item.product.name} x${item.quantity}</span><span>${formatCurrency(item.total)}</span></div>`
              )
              .join('')}
            <div class="divider"></div>
            <div class="row"><span>Subtotal</span><span>${formatCurrency(completedReceipt.subtotal)}</span></div>
            ${completedReceipt.discount > 0 ? `<div class="row"><span>Discount</span><span>-${formatCurrency(completedReceipt.discount)}</span></div>` : ''}
            <div class="row"><span>Tax</span><span>${formatCurrency(completedReceipt.tax)}</span></div>
            <div class="divider"></div>
            <div class="row total"><span>Total</span><span>${formatCurrency(completedReceipt.total)}</span></div>
            <div class="divider"></div>
            <p>Payment: ${completedReceipt.payment_method.toUpperCase()}</p>
            ${completedReceipt.amount_tendered ? `<div class="row"><span>Tendered</span><span>${formatCurrency(completedReceipt.amount_tendered)}</span></div>` : ''}
            ${completedReceipt.change ? `<div class="row"><span>Change</span><span>${formatCurrency(completedReceipt.change)}</span></div>` : ''}
            <div class="footer">
              <p>Thank you for your business!</p>
            </div>
          </body>
        </html>
      `);
      printWindow.document.close();
      printWindow.print();
    }
  }, [completedReceipt]);

  // Email receipt
  const handleEmailReceipt = React.useCallback(
    async (email: string) => {
      if (!completedReceipt) return;

      try {
        // In a real app, this would call the API
        // await salesAPI.emailReceipt(completedReceipt.saleId, email);
        console.log('Emailing receipt to:', email);
        await new Promise((resolve) => setTimeout(resolve, 1000)); // Simulate API call
      } catch (error) {
        console.error('Failed to email receipt:', error);
        throw error;
      }
    },
    [completedReceipt]
  );

  // Start new sale
  const handleNewSale = React.useCallback(() => {
    setCompletedReceipt(null);
    handleClearCart();
  }, [handleClearCart]);

  // Keyboard shortcuts
  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Ignore if typing in input
      if (
        e.target instanceof HTMLInputElement ||
        e.target instanceof HTMLTextAreaElement
      ) {
        return;
      }

      switch (e.key) {
        case 'F1':
          e.preventDefault();
          document.querySelector<HTMLInputElement>('input[placeholder*="Search"]')?.focus();
          break;
        case 'F2':
          e.preventDefault();
          handleHoldSale();
          break;
        case 'F3':
          e.preventDefault();
          setShowHeldSales(true);
          break;
        case 'F4':
          e.preventDefault();
          handleCompleteSale();
          break;
        case 'F5':
          e.preventDefault();
          handleClearCart();
          break;
        case 'F6':
          e.preventDefault();
          setShowCustomerSelect(true);
          break;
        case 'Escape':
          setIsPaymentModalOpen(false);
          setShowHeldSales(false);
          setShowCustomerSelect(false);
          setShowShortcuts(false);
          break;
        case '?':
          if (e.shiftKey) {
            e.preventDefault();
            setShowShortcuts((prev) => !prev);
          }
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleHoldSale, handleCompleteSale, handleClearCart]);

  // Show receipt preview after completed sale
  if (completedReceipt) {
    return (
      <PageWrapper title="Receipt" showBreadcrumbs={false}>
        <ReceiptPreview
          receipt={completedReceipt}
          onPrint={handlePrintReceipt}
          onEmail={handleEmailReceipt}
          onNewSale={handleNewSale}
        />
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      title="Point of Sale"
      showBreadcrumbs={false}
      fullWidth
      actions={
        <div className="flex items-center gap-2">
          {/* Held Sales Button */}
          {heldSales.length > 0 && (
            <Button
              variant="outline"
              onClick={() => setShowHeldSales(true)}
              className="relative"
            >
              <History className="h-4 w-4 mr-2" />
              Held Sales
              <span className="absolute -top-1 -right-1 h-5 w-5 flex items-center justify-center rounded-full bg-indigo-600 text-white text-xs">
                {heldSales.length}
              </span>
            </Button>
          )}

          {/* Keyboard Shortcuts */}
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setShowShortcuts(true)}
          >
            <Keyboard className="h-4 w-4" />
          </Button>
        </div>
      }
    >
      <div className="flex h-[calc(100vh-120px)] -mx-4 -mb-6">
        {/* Product Grid - Left Side */}
        <div className="flex-1 border-r border-gray-200 overflow-hidden">
          <ProductGrid
            products={products}
            categories={categories}
            selectedCategory={selectedCategory}
            onSelectCategory={setSelectedCategory}
            onAddToCart={handleAddToCart}
            searchQuery={searchQuery}
            onSearchChange={setSearchQuery}
            isLoading={productsLoading}
          />
        </div>

        {/* Cart - Right Side */}
        <div className="w-96 lg:w-[400px] flex-shrink-0 overflow-hidden">
          <Cart
            cart={cart}
            onUpdateQuantity={handleUpdateQuantity}
            onRemoveItem={handleRemoveItem}
            onClearCart={handleClearCart}
            onSelectCustomer={() => setShowCustomerSelect(true)}
            onRemoveCustomer={handleRemoveCustomer}
            onChangePaymentMethod={handleChangePaymentMethod}
            onChangeDiscount={handleChangeDiscount}
            onHoldSale={handleHoldSale}
            onCompleteSale={handleCompleteSale}
            isProcessing={isProcessing}
          />
        </div>
      </div>

      {/* Payment Modal */}
      <PaymentModal
        isOpen={isPaymentModalOpen}
        onClose={() => setIsPaymentModalOpen(false)}
        total={total}
        paymentMethod={cart.payment_method}
        onPaymentMethodChange={handleChangePaymentMethod}
        customer={cart.customer}
        onConfirmPayment={handleConfirmPayment}
        isProcessing={isProcessing}
      />

      {/* Customer Selection Modal */}
      {showCustomerSelect && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div
            className="fixed inset-0 bg-black/50"
            onClick={() => setShowCustomerSelect(false)}
          />
          <div className="flex min-h-full items-center justify-center p-4">
            <div className="relative bg-white rounded-lg shadow-xl max-w-md w-full p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold">Select Customer</h3>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowCustomerSelect(false)}
                >
                  ×
                </Button>
              </div>

              <div className="max-h-96 overflow-y-auto space-y-2">
                {customers.length === 0 ? (
                  <p className="text-center text-gray-500 py-4">
                    No customers found
                  </p>
                ) : (
                  customers.map((customer: Customer) => (
                    <button
                      key={customer.id}
                      type="button"
                      onClick={() => handleSelectCustomer(customer)}
                      className="w-full text-left p-3 rounded-lg border border-gray-200 hover:border-indigo-300 hover:bg-indigo-50 transition-colors"
                    >
                      <p className="font-medium text-gray-900">{customer.name}</p>
                      {customer.phone && (
                        <p className="text-sm text-gray-500">{customer.phone}</p>
                      )}
                    </button>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Held Sales Modal */}
      {showHeldSales && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div
            className="fixed inset-0 bg-black/50"
            onClick={() => setShowHeldSales(false)}
          />
          <div className="flex min-h-full items-center justify-center p-4">
            <div className="relative bg-white rounded-lg shadow-xl max-w-md w-full p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold">Held Sales</h3>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowHeldSales(false)}
                >
                  ×
                </Button>
              </div>

              <div className="max-h-96 overflow-y-auto space-y-2">
                {heldSales.length === 0 ? (
                  <p className="text-center text-gray-500 py-4">
                    No held sales
                  </p>
                ) : (
                  heldSales.map((heldSale) => (
                    <div
                      key={heldSale.id}
                      className="p-3 rounded-lg border border-gray-200"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm text-gray-500">
                          {new Date(heldSale.held_at).toLocaleString()}
                        </span>
                        <span className="font-medium">
                          {formatCurrency(heldSale.sale.total)}
                        </span>
                      </div>
                      <p className="text-sm text-gray-600 mb-2">
                        {heldSale.sale.items.length} items
                        {heldSale.sale.customer && ` - ${heldSale.sale.customer.name}`}
                      </p>
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          onClick={() => handleResumeHeldSale(heldSale)}
                        >
                          Resume
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            setHeldSales((prev) =>
                              prev.filter((hs) => hs.id !== heldSale.id)
                            )
                          }
                        >
                          Delete
                        </Button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Keyboard Shortcuts Modal */}
      {showShortcuts && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div
            className="fixed inset-0 bg-black/50"
            onClick={() => setShowShortcuts(false)}
          />
          <div className="flex min-h-full items-center justify-center p-4">
            <div className="relative bg-white rounded-lg shadow-xl max-w-sm w-full p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold">Keyboard Shortcuts</h3>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowShortcuts(false)}
                >
                  ×
                </Button>
              </div>

              <div className="space-y-2">
                {KEYBOARD_SHORTCUTS.map((shortcut) => (
                  <div
                    key={shortcut.key}
                    className="flex items-center justify-between py-2"
                  >
                    <span className="text-gray-600">{shortcut.action}</span>
                    <kbd className="px-2 py-1 bg-gray-100 rounded text-sm font-mono">
                      {shortcut.key}
                    </kbd>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </PageWrapper>
  );
}
