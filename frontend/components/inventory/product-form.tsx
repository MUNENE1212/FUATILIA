/**
 * Product Form Component
 *
 * Form for creating and editing products with comprehensive fields
 * for basic info, pricing, stock management, and settings.
 *
 * WHY: A unified product form ensures consistent data entry
 * and validation across create and edit operations.
 */

'use client';

import * as React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { inventoryAPI } from '@/lib/api-client';
import type {
  Product,
  Category,
  ProductFormData,
} from '@/lib/types/inventory';
import {
  DEFAULT_PRODUCT_FORM as DEFAULT_FORM,
  productToFormData,
  formDataToApiRequest,
} from '@/lib/types/inventory';
import {
  Dialog,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { SelectSimple } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { Checkbox } from '@/components/ui/checkbox';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';

/**
 * Product form validation schema
 */
const productFormSchema = z.object({
  name: z.string().min(1, 'Product name is required').max(255),
  sku: z.string().min(1, 'SKU is required').max(100),
  barcode: z.string().max(100).optional().or(z.literal('')),
  category_id: z.number().optional().nullable(),
  description: z.string().max(1000).optional().or(z.literal('')),
  buying_price: z.number().min(0, 'Price must be non-negative'),
  selling_price: z.number().min(0, 'Price must be non-negative'),
  wholesale_price: z.number().min(0).optional().nullable(),
  current_stock: z.number().min(0, 'Stock must be non-negative'),
  alert_threshold: z.number().min(0, 'Threshold must be non-negative'),
  reorder_quantity: z.number().min(0).optional().nullable(),
  max_stock: z.number().min(0).optional().nullable(),
  image_url: z.string().url().optional().nullable().or(z.literal('')),
  is_active: z.boolean(),
  allow_decimal_qty: z.boolean().optional(),
  unit: z.string().max(20).optional().or(z.literal('')),
});

type ProductFormValues = z.infer<typeof productFormSchema>;

interface ProductFormProps {
  /** Product to edit (null for create mode) */
  product?: Product | null;
  /** Whether the form is in a modal/dialog */
  isOpen: boolean;
  /** Callback when form closes */
  onClose: () => void;
  /** Callback after successful save */
  onSuccess?: (product: Product) => void;
}

/**
 * Unit options for the select dropdown
 */
const UNIT_OPTIONS = [
  { value: 'pcs', label: 'Pieces (pcs)' },
  { value: 'kg', label: 'Kilograms (kg)' },
  { value: 'g', label: 'Grams (g)' },
  { value: 'l', label: 'Liters (l)' },
  { value: 'ml', label: 'Milliliters (ml)' },
  { value: 'm', label: 'Meters (m)' },
  { value: 'cm', label: 'Centimeters (cm)' },
  { value: 'box', label: 'Box' },
  { value: 'pack', label: 'Pack' },
  { value: 'dozen', label: 'Dozen' },
];

/**
 * Product Form component for creating and editing products.
 */
export function ProductForm({
  product,
  isOpen,
  onClose,
  onSuccess,
}: ProductFormProps) {
  const queryClient = useQueryClient();
  const [error, setError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const isEditMode = !!product;

  // Fetch categories for dropdown
  const { data: categoriesData } = useQuery({
    queryKey: ['categories'],
    queryFn: () => inventoryAPI.getCategories(),
  });

  const categories = categoriesData?.data || [];

  // Category options for select
  const categoryOptions = [
    { value: '', label: 'No category' },
    ...categories.map((cat: Category) => ({
      value: String(cat.id),
      label: cat.name,
    })),
  ];

  // Form setup
  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors, isDirty },
  } = useForm<ProductFormValues>({
    resolver: zodResolver(productFormSchema),
    defaultValues: product
      ? productToFormData(product)
      : DEFAULT_FORM,
  });

  // Reset form when product changes
  React.useEffect(() => {
    if (isOpen) {
      reset(product ? productToFormData(product) : DEFAULT_FORM);
      setError(null);
    }
  }, [product, isOpen, reset]);

  // Watch form values for calculations
  const buyingPrice = watch('buying_price') || 0;
  const sellingPrice = watch('selling_price') || 0;
  const currentStock = watch('current_stock') || 0;
  const isActive = watch('is_active');

  // Calculate profit margin
  const profitMargin = buyingPrice > 0
    ? ((sellingPrice - buyingPrice) / buyingPrice * 100).toFixed(1)
    : '0';

  // Calculate stock value
  const stockValue = currentStock * buyingPrice;

  // Handle form submission
  const onSubmit = async (data: ProductFormValues) => {
    setIsSubmitting(true);
    setError(null);

    try {
      const apiData = formDataToApiRequest(data as ProductFormData);

      let response;
      if (isEditMode && product) {
        response = await inventoryAPI.updateProduct(product.id, apiData);
      } else {
        response = await inventoryAPI.createProduct(apiData);
      }

      // Invalidate relevant queries
      queryClient.invalidateQueries({ queryKey: ['products'] });
      queryClient.invalidateQueries({ queryKey: ['inventory-summary'] });

      onSuccess?.(response.data);
      onClose();
    } catch (err) {
      const errorMessage = err instanceof Error
        ? err.message
        : `Failed to ${isEditMode ? 'update' : 'create'} product`;
      setError(errorMessage);
    } finally {
      setIsSubmitting(false);
    }
  };

  // Handle close with confirmation if dirty
  const handleClose = () => {
    if (isDirty) {
      if (confirm('You have unsaved changes. Are you sure you want to close?')) {
        onClose();
      }
    } else {
      onClose();
    }
  };

  return (
    <Dialog
      isOpen={isOpen}
      onClose={handleClose}
      title={isEditMode ? 'Edit Product' : 'Add New Product'}
      description={isEditMode
        ? 'Update product information'
        : 'Fill in the product details below'
      }
      size="lg"
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Error alert */}
        {error && (
          <Alert variant="error">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Basic Information */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Basic Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Product Name */}
              <div className="md:col-span-2">
                <Label htmlFor="name">Product Name *</Label>
                <Input
                  id="name"
                  placeholder="Enter product name"
                  {...register('name')}
                  error={!!errors.name}
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              {/* SKU */}
              <div>
                <Label htmlFor="sku">SKU *</Label>
                <Input
                  id="sku"
                  placeholder="e.g., PROD-001"
                  {...register('sku')}
                  error={!!errors.sku}
                />
                {errors.sku && (
                  <p className="text-sm text-red-500 mt-1">{errors.sku.message}</p>
                )}
              </div>

              {/* Barcode */}
              <div>
                <Label htmlFor="barcode">Barcode</Label>
                <Input
                  id="barcode"
                  placeholder="Optional barcode"
                  {...register('barcode')}
                  error={!!errors.barcode}
                />
              </div>

              {/* Category */}
              <div>
                <Label htmlFor="category_id">Category</Label>
                <SelectSimple
                  id="category_id"
                  options={categoryOptions}
                  value={watch('category_id')?.toString() || ''}
                  onChange={(value) => setValue('category_id', value ? Number(value) : null)}
                />
              </div>

              {/* Unit */}
              <div>
                <Label htmlFor="unit">Unit</Label>
                <SelectSimple
                  id="unit"
                  options={UNIT_OPTIONS}
                  value={watch('unit') || 'pcs'}
                  onChange={(value) => setValue('unit', value)}
                />
              </div>

              {/* Description */}
              <div className="md:col-span-2">
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  placeholder="Product description..."
                  rows={3}
                  {...register('description')}
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Pricing */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Pricing</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Buying Price */}
              <div>
                <Label htmlFor="buying_price">Buying Price *</Label>
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                    KES
                  </span>
                  <Input
                    id="buying_price"
                    type="number"
                    step="0.01"
                    min="0"
                    className="pl-12"
                    {...register('buying_price', { valueAsNumber: true })}
                    error={!!errors.buying_price}
                  />
                </div>
                {errors.buying_price && (
                  <p className="text-sm text-red-500 mt-1">{errors.buying_price.message}</p>
                )}
              </div>

              {/* Selling Price */}
              <div>
                <Label htmlFor="selling_price">Selling Price *</Label>
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                    KES
                  </span>
                  <Input
                    id="selling_price"
                    type="number"
                    step="0.01"
                    min="0"
                    className="pl-12"
                    {...register('selling_price', { valueAsNumber: true })}
                    error={!!errors.selling_price}
                  />
                </div>
                {errors.selling_price && (
                  <p className="text-sm text-red-500 mt-1">{errors.selling_price.message}</p>
                )}
              </div>

              {/* Wholesale Price */}
              <div>
                <Label htmlFor="wholesale_price">Wholesale Price</Label>
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                    KES
                  </span>
                  <Input
                    id="wholesale_price"
                    type="number"
                    step="0.01"
                    min="0"
                    className="pl-12"
                    {...register('wholesale_price', { valueAsNumber: true })}
                  />
                </div>
              </div>
            </div>

            {/* Profit Margin Display */}
            <div className="bg-gray-50 rounded-md p-3 flex items-center justify-between">
              <span className="text-sm text-gray-600">Profit Margin</span>
              <span className={cn(
                'text-lg font-semibold',
                parseFloat(profitMargin) >= 20 ? 'text-green-600' :
                parseFloat(profitMargin) >= 10 ? 'text-yellow-600' : 'text-red-600'
              )}>
                {profitMargin}%
              </span>
            </div>
          </CardContent>
        </Card>

        {/* Stock Management */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Stock Management</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {/* Current Stock */}
              <div>
                <Label htmlFor="current_stock">Current Stock *</Label>
                <Input
                  id="current_stock"
                  type="number"
                  step={watch('allow_decimal_qty') ? '0.01' : '1'}
                  min="0"
                  {...register('current_stock', { valueAsNumber: true })}
                  error={!!errors.current_stock}
                />
                {errors.current_stock && (
                  <p className="text-sm text-red-500 mt-1">{errors.current_stock.message}</p>
                )}
              </div>

              {/* Alert Threshold */}
              <div>
                <Label htmlFor="alert_threshold">Alert Threshold *</Label>
                <Input
                  id="alert_threshold"
                  type="number"
                  min="0"
                  {...register('alert_threshold', { valueAsNumber: true })}
                  error={!!errors.alert_threshold}
                />
                {errors.alert_threshold && (
                  <p className="text-sm text-red-500 mt-1">{errors.alert_threshold.message}</p>
                )}
              </div>

              {/* Reorder Quantity */}
              <div>
                <Label htmlFor="reorder_quantity">Reorder Qty</Label>
                <Input
                  id="reorder_quantity"
                  type="number"
                  min="0"
                  {...register('reorder_quantity', { valueAsNumber: true })}
                />
              </div>

              {/* Max Stock */}
              <div>
                <Label htmlFor="max_stock">Max Stock</Label>
                <Input
                  id="max_stock"
                  type="number"
                  min="0"
                  {...register('max_stock', { valueAsNumber: true })}
                />
              </div>
            </div>

            {/* Stock Value Display */}
            <div className="bg-gray-50 rounded-md p-3 flex items-center justify-between">
              <span className="text-sm text-gray-600">Stock Value (at cost)</span>
              <span className="text-lg font-semibold text-gray-900">
                KES {stockValue.toLocaleString('en-KE', { minimumFractionDigits: 2 })}
              </span>
            </div>
          </CardContent>
        </Card>

        {/* Settings */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Settings</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center gap-6">
              {/* Is Active */}
              <Checkbox
                id="is_active"
                label="Product is active (available for sale)"
                checked={isActive}
                onCheckedChange={(checked) => setValue('is_active', checked)}
              />

              {/* Allow Decimal Quantity */}
              <Checkbox
                id="allow_decimal_qty"
                label="Allow decimal quantities (e.g., 1.5 kg)"
                checked={watch('allow_decimal_qty') || false}
                onCheckedChange={(checked) => setValue('allow_decimal_qty', checked)}
              />
            </div>
          </CardContent>
        </Card>

        {/* Action buttons */}
        <DialogFooter>
          <Button
            type="button"
            variant="outline"
            onClick={handleClose}
            disabled={isSubmitting}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            isLoading={isSubmitting}
          >
            {isEditMode ? 'Update Product' : 'Add Product'}
          </Button>
        </DialogFooter>
      </form>
    </Dialog>
  );
}

export default ProductForm;
