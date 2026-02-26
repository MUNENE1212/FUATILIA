/**
 * Products List Page
 *
 * Displays a data table with all products including search,
 * filtering, sorting, and bulk actions.
 *
 * WHY: A comprehensive product list is essential for inventory
 * management, allowing quick access to product information.
 */

'use client';

import * as React from 'react';
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import { inventoryAPI } from '@/lib/api-client';
import type {
  Product,
  Category,
  ProductListFilters,
  StockStatus,
} from '@/lib/types/inventory';
import {
  getStockStatus,
  getStockStatusLabel,
  getStockStatusVariant,
} from '@/lib/types/inventory';
import { formatCurrency } from '@/lib/types/sales';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { SelectSimple } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Table,
  TableHeader,
  TableBody,
  TableHead,
  TableRow,
  TableCell,
  TableEmpty,
  TableLoading,
} from '@/components/ui/table';
import {
  Plus,
  Search,
  Edit,
  Trash2,
  Package,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { ProductForm } from '@/components/inventory/product-form';
import { StockAdjustment } from '@/components/inventory/stock-adjustment';
import { Dialog, DialogFooter } from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { AlertCircle } from 'lucide-react';

/**
 * Stock status filter options
 */
const STOCK_STATUS_OPTIONS = [
  { value: '', label: 'All Status' },
  { value: 'in_stock', label: 'In Stock' },
  { value: 'low_stock', label: 'Low Stock' },
  { value: 'out_of_stock', label: 'Out of Stock' },
];

/**
 * Sort field options (reserved for future use)
 */
// const SORT_OPTIONS = [
//   { value: 'name', label: 'Name' },
//   { value: 'sku', label: 'SKU' },
//   { value: 'stock_quantity', label: 'Stock' },
//   { value: 'price', label: 'Price' },
//   { value: 'created_at', label: 'Date Added' },
// ];

export default function ProductsListPage() {
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();

  // State for filters
  const [search, setSearch] = React.useState(searchParams.get('search') || '');
  const [categoryFilter, setCategoryFilter] = React.useState<string>(
    searchParams.get('category_id') || ''
  );
  const [stockStatusFilter, setStockStatusFilter] = React.useState<string>(
    searchParams.get('stock_status') || ''
  );
  const [sortBy, setSortBy] = React.useState('name');
  const [sortOrder, setSortOrder] = React.useState<'asc' | 'desc'>('asc');
  const [page, setPage] = React.useState(1);
  const [perPage] = React.useState(15);

  // Selection state
  const [selectedIds, setSelectedIds] = React.useState<Set<number>>(new Set());

  // Modal states
  const [showProductForm, setShowProductForm] = React.useState(false);
  const [editingProduct, setEditingProduct] = React.useState<Product | null>(null);
  const [showStockAdjustment, setShowStockAdjustment] = React.useState(false);
  const [adjustingProduct, setAdjustingProduct] = React.useState<Product | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = React.useState(false);
  const [deletingProduct, setDeletingProduct] = React.useState<Product | null>(null);
  const [showBulkDeleteConfirm, setShowBulkDeleteConfirm] = React.useState(false);

  // Build query params
  const queryParams: ProductListFilters = {
    search: search || undefined,
    category_id: categoryFilter ? Number(categoryFilter) : undefined,
    stock_status: stockStatusFilter as StockStatus || undefined,
    sort_by: sortBy as ProductListFilters['sort_by'],
    sort_order: sortOrder,
    page,
    per_page: perPage,
  };

  // Fetch products
  const {
    data: productsData,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['products', queryParams],
    queryFn: () => inventoryAPI.getProducts(queryParams as Record<string, unknown>),
  });

  // Fetch categories for filter
  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => inventoryAPI.getCategories(),
  });

  const products = productsData?.data || [];
  const totalProducts = productsData?.total || 0;
  const totalPages = productsData?.total_pages || 1;
  const categories = categoriesData?.data || [];

  // Category filter options
  const categoryOptions = [
    { value: '', label: 'All Categories' },
    ...categories.map((cat: Category) => ({
      value: String(cat.id),
      label: cat.name,
    })),
  ];

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: number) => inventoryAPI.deleteProduct(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products'] });
      queryClient.invalidateQueries({ queryKey: ['inventory-summary'] });
      setShowDeleteConfirm(false);
      setDeletingProduct(null);
    },
  });

  // Bulk delete mutation
  const bulkDeleteMutation = useMutation({
    mutationFn: (ids: number[]) => inventoryAPI.bulkDeleteProducts(ids),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products'] });
      queryClient.invalidateQueries({ queryKey: ['inventory-summary'] });
      setShowBulkDeleteConfirm(false);
      setSelectedIds(new Set());
    },
  });

  // Handle search change
  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearch(e.target.value);
    setPage(1);
  };

  // Handle filter change
  const handleFilterChange = (filterType: string, value: string) => {
    switch (filterType) {
      case 'category':
        setCategoryFilter(value);
        break;
      case 'stock_status':
        setStockStatusFilter(value);
        break;
    }
    setPage(1);
  };

  // Handle sort
  const handleSort = (field: string) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(field);
      setSortOrder('asc');
    }
  };

  // Handle select all
  const handleSelectAll = () => {
    if (selectedIds.size === products.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(products.map((p: Product) => p.id)));
    }
  };

  // Handle select one
  const handleSelectOne = (id: number) => {
    const newSet = new Set(selectedIds);
    if (newSet.has(id)) {
      newSet.delete(id);
    } else {
      newSet.add(id);
    }
    setSelectedIds(newSet);
  };

  // Handle edit
  const handleEdit = (product: Product) => {
    setEditingProduct(product);
    setShowProductForm(true);
  };

  // Handle delete
  const handleDelete = (product: Product) => {
    setDeletingProduct(product);
    setShowDeleteConfirm(true);
  };

  // Handle stock adjustment
  const handleStockAdjust = (product: Product) => {
    setAdjustingProduct(product);
    setShowStockAdjustment(true);
  };

  // Clear all filters
  const clearFilters = () => {
    setSearch('');
    setCategoryFilter('');
    setStockStatusFilter('');
    setPage(1);
  };

  const hasActiveFilters = search || categoryFilter || stockStatusFilter;

  return (
    <PageWrapper
      title="Products"
      description={`${totalProducts} products in inventory`}
      actions={
        <Button onClick={() => {
          setEditingProduct(null);
          setShowProductForm(true);
        }}>
          <Plus className="h-4 w-4 mr-2" />
          Add Product
        </Button>
      }
    >
      {/* Filters Bar */}
      <div className="bg-white rounded-lg border border-gray-200 p-4 mb-6">
        <div className="flex flex-col lg:flex-row gap-4">
          {/* Search */}
          <div className="flex-1">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Search products by name, SKU, or barcode..."
                value={search}
                onChange={handleSearchChange}
                className="pl-10"
              />
            </div>
          </div>

          {/* Category Filter */}
          <div className="w-full lg:w-48">
            <SelectSimple
              options={categoryOptions}
              value={categoryFilter}
              onChange={(value) => handleFilterChange('category', value)}
              placeholder="Category"
            />
          </div>

          {/* Stock Status Filter */}
          <div className="w-full lg:w-40">
            <SelectSimple
              options={STOCK_STATUS_OPTIONS}
              value={stockStatusFilter}
              onChange={(value) => handleFilterChange('stock_status', value)}
              placeholder="Status"
            />
          </div>

          {/* Clear Filters */}
          {hasActiveFilters && (
            <Button variant="ghost" onClick={clearFilters}>
              <X className="h-4 w-4 mr-1" />
              Clear
            </Button>
          )}
        </div>

        {/* Active Filters Display */}
        {hasActiveFilters && (
          <div className="flex flex-wrap gap-2 mt-3 pt-3 border-t border-gray-200">
            <span className="text-sm text-gray-500">Active filters:</span>
            {search && (
              <Badge variant="secondary">
                Search: {search}
              </Badge>
            )}
            {categoryFilter && (
              <Badge variant="secondary">
                Category: {categories.find((c: Category) => String(c.id) === categoryFilter)?.name}
              </Badge>
            )}
            {stockStatusFilter && (
              <Badge variant="secondary">
                Status: {getStockStatusLabel(stockStatusFilter as StockStatus)}
              </Badge>
            )}
          </div>
        )}
      </div>

      {/* Bulk Actions Bar */}
      {selectedIds.size > 0 && (
        <div className="bg-indigo-50 rounded-lg border border-indigo-200 p-3 mb-4 flex items-center justify-between">
          <span className="text-sm text-indigo-700">
            {selectedIds.size} product{selectedIds.size !== 1 ? 's' : ''} selected
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setSelectedIds(new Set())}
            >
              Clear Selection
            </Button>
            <Button
              variant="destructive"
              size="sm"
              onClick={() => setShowBulkDeleteConfirm(true)}
            >
              <Trash2 className="h-4 w-4 mr-1" />
              Delete Selected
            </Button>
          </div>
        </div>
      )}

      {/* Products Table */}
      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-12">
                <Checkbox
                  checked={selectedIds.size === products.length && products.length > 0}
                  onCheckedChange={handleSelectAll}
                />
              </TableHead>
              <TableHead className="w-16">Image</TableHead>
              <TableHead
                sortable
                sortDirection={sortBy === 'name' ? sortOrder : null}
                onSort={() => handleSort('name')}
              >
                Product Name
              </TableHead>
              <TableHead
                sortable
                sortDirection={sortBy === 'sku' ? sortOrder : null}
                onSort={() => handleSort('sku')}
              >
                SKU
              </TableHead>
              <TableHead>Category</TableHead>
              <TableHead
                sortable
                sortDirection={sortBy === 'stock_quantity' ? sortOrder : null}
                onSort={() => handleSort('stock_quantity')}
              >
                Stock
              </TableHead>
              <TableHead
                sortable
                sortDirection={sortBy === 'price' ? sortOrder : null}
                onSort={() => handleSort('price')}
              >
                Price
              </TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="w-24">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableLoading colSpan={9} />
            ) : error ? (
              <TableRow>
                <TableCell colSpan={9} className="text-center py-8 text-red-500">
                  Failed to load products. Please try again.
                </TableCell>
              </TableRow>
            ) : products.length === 0 ? (
              <TableEmpty
                message="No products found"
                description={hasActiveFilters ? 'Try adjusting your filters' : 'Add your first product to get started'}
                colSpan={9}
              />
            ) : (
              products.map((product: Product) => {
                const stockStatus = getStockStatus(product);
                return (
                  <TableRow key={product.id}>
                    <TableCell>
                      <Checkbox
                        checked={selectedIds.has(product.id)}
                        onCheckedChange={() => handleSelectOne(product.id)}
                      />
                    </TableCell>
                    <TableCell>
                      <div className="h-10 w-10 rounded bg-gray-100 flex items-center justify-center overflow-hidden">
                        {product.image_url ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img
                            src={product.image_url}
                            alt={product.name}
                            className="h-full w-full object-cover"
                          />
                        ) : (
                          <Package className="h-5 w-5 text-gray-400" />
                        )}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div>
                        <p className="font-medium text-gray-900">{product.name}</p>
                        {product.barcode && (
                          <p className="text-xs text-gray-500">{product.barcode}</p>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>
                      <span className="font-mono text-sm">{product.sku}</span>
                    </TableCell>
                    <TableCell>
                      {product.category ? (
                        <Badge variant="default">{product.category.name}</Badge>
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div>
                        <p className={cn(
                          'font-medium',
                          stockStatus === 'out_of_stock' && 'text-red-600',
                          stockStatus === 'low_stock' && 'text-yellow-600'
                        )}>
                          {product.stock_quantity} {product.unit || 'pcs'}
                        </p>
                        {product.min_stock_level && (
                          <p className="text-xs text-gray-500">
                            Min: {product.min_stock_level}
                          </p>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div>
                        <p className="font-medium">{formatCurrency(product.price)}</p>
                        {product.cost_price && (
                          <p className="text-xs text-gray-500">
                            Cost: {formatCurrency(product.cost_price)}
                          </p>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant={getStockStatusVariant(stockStatus)}>
                        {getStockStatusLabel(stockStatus)}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleEdit(product)}
                          title="Edit product"
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleStockAdjust(product)}
                          title="Adjust stock"
                        >
                          <ArrowUpDown className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleDelete(product)}
                          title="Delete product"
                          className="text-red-600 hover:text-red-700"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-gray-500">
            Showing {((page - 1) * perPage) + 1} to {Math.min(page * perPage, totalProducts)} of {totalProducts} products
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page - 1)}
              disabled={page === 1}
            >
              <ChevronLeft className="h-4 w-4" />
              Previous
            </Button>
            <div className="flex items-center gap-1">
              {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                let pageNum: number;
                if (totalPages <= 5) {
                  pageNum = i + 1;
                } else if (page <= 3) {
                  pageNum = i + 1;
                } else if (page >= totalPages - 2) {
                  pageNum = totalPages - 4 + i;
                } else {
                  pageNum = page - 2 + i;
                }
                return (
                  <Button
                    key={pageNum}
                    variant={page === pageNum ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setPage(pageNum)}
                    className="w-8"
                  >
                    {pageNum}
                  </Button>
                );
              })}
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page + 1)}
              disabled={page === totalPages}
            >
              Next
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}

      {/* Product Form Modal */}
      <ProductForm
        product={editingProduct}
        isOpen={showProductForm}
        onClose={() => {
          setShowProductForm(false);
          setEditingProduct(null);
        }}
        onSuccess={() => {
          setShowProductForm(false);
          setEditingProduct(null);
        }}
      />

      {/* Stock Adjustment Modal */}
      <StockAdjustment
        product={adjustingProduct}
        isOpen={showStockAdjustment}
        onClose={() => {
          setShowStockAdjustment(false);
          setAdjustingProduct(null);
        }}
        onSuccess={() => {
          setShowStockAdjustment(false);
          setAdjustingProduct(null);
        }}
      />

      {/* Delete Confirmation Modal */}
      <Dialog
        isOpen={showDeleteConfirm}
        onClose={() => {
          setShowDeleteConfirm(false);
          setDeletingProduct(null);
        }}
        title="Delete Product"
        size="sm"
      >
        <div className="space-y-4">
          <Alert variant="warning">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              This action cannot be undone.
            </AlertDescription>
          </Alert>
          <p>
            Are you sure you want to delete <strong>{deletingProduct?.name}</strong>?
            This will remove the product and all associated data.
          </p>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowDeleteConfirm(false);
                setDeletingProduct(null);
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              isLoading={deleteMutation.isPending}
              onClick={() => {
                if (deletingProduct) {
                  deleteMutation.mutate(deletingProduct.id);
                }
              }}
            >
              Delete
            </Button>
          </DialogFooter>
        </div>
      </Dialog>

      {/* Bulk Delete Confirmation Modal */}
      <Dialog
        isOpen={showBulkDeleteConfirm}
        onClose={() => setShowBulkDeleteConfirm(false)}
        title="Delete Selected Products"
        size="sm"
      >
        <div className="space-y-4">
          <Alert variant="warning">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              This action cannot be undone.
            </AlertDescription>
          </Alert>
          <p>
            Are you sure you want to delete <strong>{selectedIds.size}</strong> products?
            This will remove all selected products and their associated data.
          </p>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowBulkDeleteConfirm(false)}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              isLoading={bulkDeleteMutation.isPending}
              onClick={() => {
                bulkDeleteMutation.mutate(Array.from(selectedIds));
              }}
            >
              Delete {selectedIds.size} Products
            </Button>
          </DialogFooter>
        </div>
      </Dialog>
    </PageWrapper>
  );
}
