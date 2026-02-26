/**
 * Stock Adjustment Component
 *
 * Form component for adjusting product stock quantities.
 * Provides reason selection and notes for audit trail.
 *
 * WHY: Proper stock adjustment tracking with reasons ensures
 * accurate inventory records and audit compliance.
 */

'use client';

import * as React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQueryClient } from '@tanstack/react-query';
import { inventoryAPI } from '@/lib/api-client';
import type {
  Product,
} from '@/lib/types/inventory';
import { STOCK_MOVEMENT_REASON_LABELS as REASON_LABELS } from '@/lib/types/inventory';
import {
  Dialog,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { SelectSimple } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { AlertCircle, Plus, Minus } from 'lucide-react';

/**
 * Stock adjustment form schema
 */
const stockAdjustmentSchema = z.object({
  quantity: z.number().refine((val) => val !== 0, {
    message: 'Quantity cannot be zero',
  }),
  reason: z.enum([
    'restock',
    'return',
    'damage',
    'theft',
    'correction',
    'transfer',
    'adjustment',
  ] as const),
  notes: z.string().optional(),
});

type StockAdjustmentFormData = z.infer<typeof stockAdjustmentSchema>;

/**
 * Form reason type (excludes 'sale' which is handled by POS)
 */
type FormReasonType = 'restock' | 'return' | 'damage' | 'theft' | 'correction' | 'transfer' | 'adjustment';

interface StockAdjustmentProps {
  /** Product to adjust stock for */
  product: Product | null;
  /** Whether the dialog is open */
  isOpen: boolean;
  /** Callback when dialog closes */
  onClose: () => void;
  /** Callback after successful adjustment */
  onSuccess?: () => void;
}

/**
 * Reason options for the select dropdown
 */
const REASON_OPTIONS = Object.entries(REASON_LABELS)
  .filter(([key]) => key !== 'sale') // Exclude 'sale' - that's handled by POS
  .map(([value, label]) => ({
    value,
    label,
  }));

/**
 * Stock Adjustment form component.
 */
export function StockAdjustment({
  product,
  isOpen,
  onClose,
  onSuccess,
}: StockAdjustmentProps) {
  const queryClient = useQueryClient();
  const [error, setError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [adjustmentType, setAdjustmentType] = React.useState<'increase' | 'decrease'>('increase');

  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors },
  } = useForm<StockAdjustmentFormData>({
    resolver: zodResolver(stockAdjustmentSchema),
    defaultValues: {
      quantity: 1,
      reason: 'restock',
      notes: '',
    },
  });

  const watchedQuantity = watch('quantity');

  // Reset form when product changes
  React.useEffect(() => {
    if (product) {
      reset({
        quantity: 1,
        reason: 'restock',
        notes: '',
      });
      setAdjustmentType('increase');
      setError(null);
    }
  }, [product, reset]);

  // Calculate new stock level
  const calculateNewStock = () => {
    if (!product) return 0;
    const qty = watchedQuantity || 0;
    return product.stock_quantity + qty;
  };

  const newStock = calculateNewStock();

  // Handle form submission
  const onSubmit = async (data: StockAdjustmentFormData) => {
    if (!product) return;

    // Validate new stock won't be negative
    if (newStock < 0) {
      setError('Adjustment would result in negative stock');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      await inventoryAPI.adjustStock({
        product_id: product.id,
        quantity: data.quantity,
        reason: data.reason,
        notes: data.notes,
      });

      // Invalidate relevant queries
      queryClient.invalidateQueries({ queryKey: ['products'] });
      queryClient.invalidateQueries({ queryKey: ['low-stock-products'] });
      queryClient.invalidateQueries({ queryKey: ['inventory-summary'] });

      onSuccess?.();
      onClose();
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to adjust stock';
      setError(errorMessage);
    } finally {
      setIsSubmitting(false);
    }
  };

  // Handle close with reset
  const handleClose = () => {
    reset();
    setError(null);
    onClose();
  };

  if (!product) return null;

  return (
    <Dialog
      isOpen={isOpen}
      onClose={handleClose}
      title="Adjust Stock"
      description={`Adjusting stock for ${product.name}`}
      size="md"
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {/* Current stock display */}
        <div className="bg-gray-50 rounded-lg p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Current Stock</p>
              <p className="text-2xl font-bold text-gray-900">
                {product.stock_quantity} <span className="text-sm font-normal">{product.unit || 'pcs'}</span>
              </p>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-500">SKU</p>
              <p className="text-sm font-mono text-gray-700">{product.sku}</p>
            </div>
          </div>
        </div>

        {/* Error alert */}
        {error && (
          <Alert variant="error">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Adjustment type toggle */}
        <div>
          <Label className="text-sm font-medium mb-2 block">Adjustment Type</Label>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                setAdjustmentType('increase');
                const currentQty = Math.abs(watchedQuantity || 1);
                setValue('quantity', currentQty);
              }}
              className={`flex-1 flex items-center justify-center gap-2 py-2 px-4 rounded-md border transition-colors ${
                adjustmentType === 'increase'
                  ? 'bg-green-50 border-green-300 text-green-700'
                  : 'bg-white border-gray-300 text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Plus className="h-4 w-4" />
              Add Stock
            </button>
            <button
              type="button"
              onClick={() => {
                setAdjustmentType('decrease');
                const currentQty = Math.abs(watchedQuantity || 1);
                setValue('quantity', -currentQty);
              }}
              className={`flex-1 flex items-center justify-center gap-2 py-2 px-4 rounded-md border transition-colors ${
                adjustmentType === 'decrease'
                  ? 'bg-red-50 border-red-300 text-red-700'
                  : 'bg-white border-gray-300 text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Minus className="h-4 w-4" />
              Remove Stock
            </button>
          </div>
        </div>

        {/* Quantity input */}
        <div>
          <Label htmlFor="quantity">Quantity</Label>
          <Input
            id="quantity"
            type="number"
            step={product.allow_decimal_qty ? '0.01' : '1'}
            {...register('quantity', { valueAsNumber: true })}
            error={!!errors.quantity}
          />
          {errors.quantity && (
            <p className="text-sm text-red-500 mt-1">{errors.quantity.message}</p>
          )}
        </div>

        {/* Reason select */}
        <div>
          <Label htmlFor="reason">Reason</Label>
          <SelectSimple
            id="reason"
            options={REASON_OPTIONS}
            {...register('reason')}
            value={watch('reason')}
            onChange={(value) => setValue('reason', value as FormReasonType)}
          />
          {errors.reason && (
            <p className="text-sm text-red-500 mt-1">{errors.reason.message}</p>
          )}
        </div>

        {/* Notes textarea */}
        <div>
          <Label htmlFor="notes">Notes (Optional)</Label>
          <Textarea
            id="notes"
            placeholder="Add any additional details about this adjustment..."
            rows={3}
            {...register('notes')}
          />
        </div>

        {/* New stock preview */}
        <div className={`rounded-lg p-4 ${
          newStock < 0
            ? 'bg-red-50 border border-red-200'
            : newStock < (product.min_stock_level || 10)
            ? 'bg-yellow-50 border border-yellow-200'
            : 'bg-green-50 border border-green-200'
        }`}>
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium">New Stock Level</p>
            <p className={`text-xl font-bold ${
              newStock < 0
                ? 'text-red-700'
                : newStock < (product.min_stock_level || 10)
                ? 'text-yellow-700'
                : 'text-green-700'
            }`}>
              {newStock} <span className="text-sm font-normal">{product.unit || 'pcs'}</span>
            </p>
          </div>
          {newStock < (product.min_stock_level || 10) && newStock >= 0 && (
            <p className="text-xs text-yellow-600 mt-1">
              Warning: This will be below the alert threshold of {product.min_stock_level || 10}
            </p>
          )}
        </div>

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
            disabled={newStock < 0}
          >
            Confirm Adjustment
          </Button>
        </DialogFooter>
      </form>
    </Dialog>
  );
}

export default StockAdjustment;
