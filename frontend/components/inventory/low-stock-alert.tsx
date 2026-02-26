/**
 * Low Stock Alert Component
 *
 * Dashboard widget showing products that are low on stock.
 * Provides quick visibility into inventory items that need attention.
 *
 * WHY: Early visibility into low stock items helps prevent stockouts
 * and ensures timely reordering.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import { AlertTriangle, ArrowRight, Package } from 'lucide-react';
import { inventoryAPI } from '@/lib/api-client';
import type { Product } from '@/lib/types/inventory';
import { getStockStatusLabel, getStockStatusVariant } from '@/lib/types/inventory';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

interface LowStockAlertProps {
  /** Maximum number of items to show */
  limit?: number;
  /** Whether to show in compact mode */
  compact?: boolean;
  /** Additional className */
  className?: string;
}

/**
 * Low Stock Alert widget for dashboard display.
 */
export function LowStockAlert({
  limit = 5,
  compact = false,
  className,
}: LowStockAlertProps) {
  // Fetch low stock products
  const { data, isLoading, error } = useQuery({
    queryKey: ['low-stock-products', limit],
    queryFn: () => inventoryAPI.getLowStockProducts({ per_page: limit }),
    refetchInterval: 300000, // Refresh every 5 minutes
  });

  const products = data?.data || [];

  // Loading state
  if (isLoading) {
    return (
      <Card className={className}>
        <CardHeader className="pb-2">
          <CardTitle className="text-base flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-yellow-500" />
            Low Stock Alert
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center py-4">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-yellow-500 border-t-transparent" />
          </div>
        </CardContent>
      </Card>
    );
  }

  // Error state
  if (error) {
    return (
      <Card className={className}>
        <CardHeader className="pb-2">
          <CardTitle className="text-base flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-yellow-500" />
            Low Stock Alert
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-red-500">Failed to load low stock items</p>
        </CardContent>
      </Card>
    );
  }

  // No low stock items
  if (products.length === 0) {
    return (
      <Card className={className}>
        <CardHeader className="pb-2">
          <CardTitle className="text-base flex items-center gap-2">
            <Package className="h-5 w-5 text-green-500" />
            Stock Status
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-4">
            <Package className="h-8 w-8 text-green-500 mx-auto mb-2" />
            <p className="text-sm text-gray-600">All products are well stocked</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  // Compact mode - just show count
  if (compact) {
    return (
      <Link href="/inventory/products?stock_status=low_stock">
        <Card className={cn('hover:border-yellow-300 transition-colors cursor-pointer', className)}>
          <CardContent className="pt-4">
            <div className="flex items-center gap-3">
              <div className="rounded-full bg-yellow-100 p-2">
                <AlertTriangle className="h-5 w-5 text-yellow-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{products.length}</p>
                <p className="text-sm text-gray-500">Low Stock Items</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </Link>
    );
  }

  // Full display
  return (
    <Card className={className}>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-yellow-500" />
            Low Stock Alert
          </CardTitle>
          <Badge variant="warning">{products.length} items</Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {products.map((product: Product) => (
            <Link
              key={product.id}
              href={`/inventory/products?search=${product.sku}`}
              className="block p-3 rounded-lg border border-gray-200 hover:border-yellow-300 hover:bg-yellow-50/50 transition-colors"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-gray-900 truncate">{product.name}</p>
                  <p className="text-sm text-gray-500">SKU: {product.sku}</p>
                </div>
                <div className="text-right">
                  <Badge variant={getStockStatusVariant(
                    product.stock_quantity <= 0 ? 'out_of_stock' : 'low_stock'
                  )}>
                    {getStockStatusLabel(
                      product.stock_quantity <= 0 ? 'out_of_stock' : 'low_stock'
                    )}
                  </Badge>
                  <p className="text-sm font-medium mt-1">
                    {product.stock_quantity} left
                  </p>
                </div>
              </div>
              {product.category && (
                <p className="text-xs text-gray-400 mt-1">{product.category.name}</p>
              )}
            </Link>
          ))}
        </div>

        <div className="mt-4 pt-4 border-t border-gray-200">
          <Link href="/inventory/products?stock_status=low_stock">
            <Button variant="outline" className="w-full">
              View All Low Stock
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}

export default LowStockAlert;
