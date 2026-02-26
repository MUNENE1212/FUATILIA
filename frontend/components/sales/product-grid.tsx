/**
 * Product Grid Component
 *
 * Displays a responsive grid of products with search and category filtering.
 * Used in the POS system for browsing and selecting products.
 *
 * WHY: A well-organized product grid enables quick product discovery
 * and selection, which is critical for efficient POS operations.
 */

'use client';

import * as React from 'react';
import { Search, Package, Filter, X } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { ProductCard } from './product-card';
import type { Product, Category } from '@/lib/types/sales';

interface ProductGridProps {
  /** List of products to display */
  products: Product[];
  /** List of categories for filtering */
  categories: Category[];
  /** Currently selected category ID (null for all) */
  selectedCategory: number | null;
  /** Callback when category is selected */
  onSelectCategory: (categoryId: number | null) => void;
  /** Callback when product is added to cart */
  onAddToCart: (product: Product) => void;
  /** Search query string */
  searchQuery: string;
  /** Callback when search query changes */
  onSearchChange: (query: string) => void;
  /** Whether products are loading */
  isLoading?: boolean;
  /** Additional CSS classes */
  className?: string;
}

/**
 * ProductGrid component for displaying products in the POS.
 * Features:
 * - Responsive grid layout
 * - Search bar for quick product lookup
 * - Category filter tabs
 * - Product cards with add to cart
 * - Loading and empty states
 */
export function ProductGrid({
  products,
  categories,
  selectedCategory,
  onSelectCategory,
  onAddToCart,
  searchQuery,
  onSearchChange,
  isLoading = false,
  className,
}: ProductGridProps) {
  // Debounced search handler
  const [localSearch, setLocalSearch] = React.useState(searchQuery);
  const searchTimeoutRef = React.useRef<NodeJS.Timeout | null>(null);

  React.useEffect(() => {
    setLocalSearch(searchQuery);
  }, [searchQuery]);

  const handleSearchChange = React.useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const value = e.target.value;
      setLocalSearch(value);

      // Clear previous timeout
      if (searchTimeoutRef.current) {
        clearTimeout(searchTimeoutRef.current);
      }

      // Debounce the search callback
      searchTimeoutRef.current = setTimeout(() => {
        onSearchChange(value);
      }, 300);
    },
    [onSearchChange]
  );

  const handleClearSearch = React.useCallback(() => {
    setLocalSearch('');
    onSearchChange('');
  }, [onSearchChange]);

  // Keyboard shortcut for search focus (Ctrl+K or /)
  const searchInputRef = React.useRef<HTMLInputElement>(null);

  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey && e.key === 'k') || (e.key === '/' && !e.ctrlKey)) {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <div className={cn('flex flex-col h-full', className)}>
      {/* Search and Filter Bar */}
      <div className="sticky top-0 z-10 bg-white border-b border-gray-200 px-4 py-3">
        <div className="flex items-center gap-3">
          {/* Search Input */}
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <Input
              ref={searchInputRef}
              type="text"
              placeholder="Search products... (Ctrl+K)"
              value={localSearch}
              onChange={handleSearchChange}
              className="pl-10 pr-10"
            />
            {localSearch && (
              <button
                type="button"
                onClick={handleClearSearch}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          {/* Filter toggle (future enhancement) */}
          <Button variant="outline" size="icon" className="shrink-0">
            <Filter className="h-4 w-4" />
          </Button>
        </div>

        {/* Category Tabs */}
        <div className="mt-3 -mx-4 px-4 overflow-x-auto scrollbar-hide">
          <div className="flex items-center gap-2 min-w-max pb-1">
            {/* All Products Tab */}
            <button
              type="button"
              onClick={() => onSelectCategory(null)}
              className={cn(
                'px-4 py-1.5 rounded-full text-sm font-medium transition-colors whitespace-nowrap',
                selectedCategory === null
                  ? 'bg-indigo-100 text-indigo-700'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              )}
            >
              All Products
            </button>

            {/* Category Tabs */}
            {categories.map((category) => (
              <button
                key={category.id}
                type="button"
                onClick={() => onSelectCategory(category.id)}
                className={cn(
                  'px-4 py-1.5 rounded-full text-sm font-medium transition-colors whitespace-nowrap',
                  selectedCategory === category.id
                    ? 'bg-indigo-100 text-indigo-700'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                )}
                style={
                  category.color
                    ? {
                        backgroundColor:
                          selectedCategory === category.id
                            ? `${category.color}20`
                            : undefined,
                        color:
                          selectedCategory === category.id
                            ? category.color
                            : undefined,
                      }
                    : undefined
                }
              >
                {category.name}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Products Grid */}
      <div className="flex-1 overflow-y-auto p-4">
        {isLoading ? (
          <ProductGridSkeleton />
        ) : products.length === 0 ? (
          <EmptyProductState
            searchQuery={searchQuery}
            selectedCategory={selectedCategory}
            categories={categories}
          />
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 2xl:grid-cols-6 gap-3">
            {products.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
                onAddToCart={onAddToCart}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

/**
 * Loading skeleton for the product grid
 */
function ProductGridSkeleton() {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 2xl:grid-cols-6 gap-3">
      {Array.from({ length: 12 }).map((_, i) => (
        <div
          key={i}
          className="bg-white rounded-lg border border-gray-200 overflow-hidden"
        >
          <div className="aspect-square bg-gray-100 animate-pulse" />
          <div className="p-3 space-y-2">
            <div className="h-4 bg-gray-200 rounded animate-pulse" />
            <div className="h-3 bg-gray-100 rounded animate-pulse w-1/2" />
            <div className="h-5 bg-gray-200 rounded animate-pulse w-1/3" />
          </div>
        </div>
      ))}
    </div>
  );
}

/**
 * Empty state when no products match filters
 */
interface EmptyProductStateProps {
  searchQuery: string;
  selectedCategory: number | null;
  categories: Category[];
}

function EmptyProductState({
  searchQuery,
  selectedCategory,
  categories,
}: EmptyProductStateProps) {
  const categoryName = selectedCategory
    ? categories.find((c) => c.id === selectedCategory)?.name
    : null;

  return (
    <div className="flex flex-col items-center justify-center h-full py-12 px-4 text-center">
      <div className="rounded-full bg-gray-100 p-6 mb-4">
        <Package className="h-12 w-12 text-gray-400" />
      </div>
      <h3 className="text-lg font-medium text-gray-900 mb-2">
        No products found
      </h3>
      <p className="text-sm text-gray-500 max-w-sm">
        {searchQuery
          ? `No products match "${searchQuery}". Try a different search term.`
          : categoryName
            ? `No products in the "${categoryName}" category.`
            : 'No products available. Add products to your inventory to get started.'}
      </p>
    </div>
  );
}

export default ProductGrid;
