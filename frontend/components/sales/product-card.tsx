/**
 * Product Card Component
 *
 * Displays a single product in a card format for the POS grid.
 * Shows product image, name, SKU, price, and stock status.
 * Provides add to cart functionality with a click action.
 *
 * WHY: Product cards provide a consistent, touch-friendly interface
 * for quickly adding products to the cart in a POS environment.
 */

'use client';

import * as React from 'react';
import Image from 'next/image';
import { Package, Plus, AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import type { Product, StockStatus } from '@/lib/types/sales';
import { getStockStatus, formatCurrency } from '@/lib/types/sales';

interface ProductCardProps {
  /** Product data to display */
  product: Product;
  /** Callback when product is added to cart */
  onAddToCart: (product: Product) => void;
  /** Whether the card is in a loading state */
  isLoading?: boolean;
  /** Whether the product is disabled (out of stock) */
  disabled?: boolean;
  /** Additional CSS classes */
  className?: string;
}

/**
 * Get stock status indicator styling
 *
 * @param status - Stock status
 * @returns CSS classes for the status indicator
 */
function getStockStatusStyles(status: StockStatus): string {
  switch (status) {
    case 'out_of_stock':
      return 'bg-red-100 text-red-700';
    case 'low_stock':
      return 'bg-yellow-100 text-yellow-700';
    case 'in_stock':
    default:
      return 'bg-green-100 text-green-700';
  }
}

/**
 * Get stock status label text
 *
 * @param status - Stock status
 * @returns Human-readable status label
 */
function getStockStatusLabel(status: StockStatus): string {
  switch (status) {
    case 'out_of_stock':
      return 'Out of Stock';
    case 'low_stock':
      return 'Low Stock';
    case 'in_stock':
    default:
      return 'In Stock';
  }
}

/**
 * ProductCard component for displaying products in the POS grid.
 * Features:
 * - Product image placeholder
 * - Name, SKU, price display
 * - Stock status indicator
 * - Add to cart button
 * - Touch-friendly design
 */
export function ProductCard({
  product,
  onAddToCart,
  isLoading = false,
  disabled = false,
  className,
}: ProductCardProps) {
  const stockStatus = getStockStatus(product);
  const isOutOfStock = stockStatus === 'out_of_stock';
  const isDisabled = disabled || isOutOfStock || isLoading;

  const handleClick = React.useCallback(() => {
    if (!isDisabled) {
      onAddToCart(product);
    }
  }, [isDisabled, onAddToCart, product]);

  const handleKeyDown = React.useCallback(
    (event: React.KeyboardEvent) => {
      if ((event.key === 'Enter' || event.key === ' ') && !isDisabled) {
        event.preventDefault();
        onAddToCart(product);
      }
    },
    [isDisabled, onAddToCart, product]
  );

  return (
    <Card
      className={cn(
        'relative overflow-hidden transition-all duration-200 cursor-pointer',
        'hover:shadow-md hover:border-indigo-300',
        'focus-within:ring-2 focus-within:ring-indigo-500 focus-within:ring-offset-2',
        isDisabled && 'opacity-60 cursor-not-allowed hover:shadow-sm hover:border-gray-200',
        className
      )}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      tabIndex={isDisabled ? -1 : 0}
      role="button"
      aria-label={`Add ${product.name} to cart, ${formatCurrency(product.price)}`}
      aria-disabled={isDisabled}
    >
      {/* Product Image */}
      <div className="relative aspect-square bg-gray-100 flex items-center justify-center overflow-hidden">
        {product.image_url ? (
          <Image
            src={product.image_url}
            alt={product.name}
            fill
            className="object-cover"
            sizes="(max-width: 640px) 50vw, (max-width: 768px) 33vw, (max-width: 1024px) 25vw, 20vw"
          />
        ) : (
          <Package className="w-12 h-12 text-gray-400" aria-hidden="true" />
        )}

        {/* Out of stock overlay */}
        {isOutOfStock && (
          <div className="absolute inset-0 bg-black/40 flex items-center justify-center">
            <AlertCircle className="w-8 h-8 text-white" aria-hidden="true" />
          </div>
        )}

        {/* Add button overlay on hover */}
        {!isDisabled && (
          <div className="absolute inset-0 bg-indigo-600/0 hover:bg-indigo-600/80 transition-colors flex items-center justify-center group">
            <Button
              size="icon"
              variant="ghost"
              className="opacity-0 group-hover:opacity-100 bg-white text-indigo-600 hover:bg-white hover:text-indigo-700 h-12 w-12 rounded-full"
              aria-hidden="true"
              tabIndex={-1}
            >
              <Plus className="h-6 w-6" />
            </Button>
          </div>
        )}
      </div>

      {/* Product Info */}
      <div className="p-3 space-y-2">
        {/* Product name */}
        <h3 className="font-medium text-gray-900 text-sm line-clamp-2 min-h-[2.5rem]">
          {product.name}
        </h3>

        {/* SKU */}
        <p className="text-xs text-gray-500 font-mono truncate">
          {product.sku}
        </p>

        {/* Price and stock row */}
        <div className="flex items-center justify-between gap-2">
          <span className="font-bold text-gray-900 text-base">
            {formatCurrency(product.price)}
          </span>

          {/* Stock indicator */}
          <span
            className={cn(
              'px-2 py-0.5 rounded-full text-xs font-medium',
              getStockStatusStyles(stockStatus)
            )}
          >
            {product.stock_quantity}
          </span>
        </div>

        {/* Stock status label */}
        <div className="pt-1">
          <span
            className={cn(
              'inline-flex items-center text-xs font-medium',
              stockStatus === 'out_of_stock' && 'text-red-600',
              stockStatus === 'low_stock' && 'text-yellow-600',
              stockStatus === 'in_stock' && 'text-green-600'
            )}
          >
            {getStockStatusLabel(stockStatus)}
          </span>
        </div>
      </div>

      {/* Loading indicator */}
      {isLoading && (
        <div className="absolute inset-0 bg-white/60 flex items-center justify-center">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
        </div>
      )}
    </Card>
  );
}

/**
 * Memoized ProductCard to prevent unnecessary re-renders
 */
export const MemoizedProductCard = React.memo(ProductCard);

export default ProductCard;
