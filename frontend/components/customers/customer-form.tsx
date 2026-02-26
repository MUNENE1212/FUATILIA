/**
 * Customer Form Component
 *
 * Form for creating and editing customers with comprehensive fields
 * for contact info, credit management, and settings.
 *
 * WHY: A unified customer form ensures consistent data entry
 * and validation across create and edit operations.
 */

'use client';

import * as React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQueryClient } from '@tanstack/react-query';
import { customersAPI } from '@/lib/api-client';
import type {
  Customer,
  CustomerFormData,
} from '@/lib/types/customers';
import {
  DEFAULT_CUSTOMER_FORM,
  customerToFormData,
  formDataToCustomerRequest,
} from '@/lib/types/customers';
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

/**
 * Customer form validation schema
 */
const customerFormSchema = z.object({
  name: z.string().min(1, 'Customer name is required').max(255),
  phone: z.string().max(50).optional().or(z.literal('')),
  email: z.string().email('Invalid email address').max(255).optional().or(z.literal('')),
  address: z.string().max(500).optional().or(z.literal('')),
  credit_limit: z.number().min(0, 'Credit limit must be non-negative'),
  type: z.enum(['retail', 'wholesale']),
  notes: z.string().max(1000).optional().or(z.literal('')),
  is_active: z.boolean(),
});

type CustomerFormValues = z.infer<typeof customerFormSchema>;

interface CustomerFormProps {
  /** Customer to edit (null for create mode) */
  customer?: Customer | null;
  /** Whether the form is in a modal/dialog */
  isOpen: boolean;
  /** Callback when form closes */
  onClose: () => void;
  /** Callback after successful save */
  onSuccess?: (customer: Customer) => void;
}

/**
 * Customer type options for the select dropdown
 */
const CUSTOMER_TYPE_OPTIONS = [
  { value: 'retail', label: 'Retail Customer' },
  { value: 'wholesale', label: 'Wholesale Customer' },
];

/**
 * Customer Form component for creating and editing customers.
 */
export function CustomerForm({
  customer,
  isOpen,
  onClose,
  onSuccess,
}: CustomerFormProps) {
  const queryClient = useQueryClient();
  const [error, setError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const isEditMode = !!customer;

  // Form setup
  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors, isDirty },
  } = useForm<CustomerFormValues>({
    resolver: zodResolver(customerFormSchema),
    defaultValues: customer
      ? customerToFormData(customer)
      : DEFAULT_CUSTOMER_FORM,
  });

  // Reset form when customer changes
  React.useEffect(() => {
    if (isOpen) {
      reset(customer ? customerToFormData(customer) : DEFAULT_CUSTOMER_FORM);
      setError(null);
    }
  }, [customer, isOpen, reset]);

  // Watch form values for display
  const creditLimit = watch('credit_limit') || 0;
  const isActive = watch('is_active');
  const customerType = watch('type');

  // Handle form submission
  const onSubmit = async (data: CustomerFormValues) => {
    setIsSubmitting(true);
    setError(null);

    try {
      const apiData = formDataToCustomerRequest(data as CustomerFormData);

      let response;
      if (isEditMode && customer) {
        response = await customersAPI.updateCustomer(customer.id, apiData);
      } else {
        response = await customersAPI.createCustomer(apiData);
      }

      // Invalidate relevant queries
      queryClient.invalidateQueries({ queryKey: ['customers'] });

      onSuccess?.(response.data);
      onClose();
    } catch (err) {
      const errorMessage = err instanceof Error
        ? err.message
        : `Failed to ${isEditMode ? 'update' : 'create'} customer`;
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
      title={isEditMode ? 'Edit Customer' : 'Add New Customer'}
      description={isEditMode
        ? 'Update customer information'
        : 'Fill in the customer details below'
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

        {/* Contact Information */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Contact Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Customer Name */}
              <div className="md:col-span-2">
                <Label htmlFor="name">Customer Name *</Label>
                <Input
                  id="name"
                  placeholder="Enter customer or business name"
                  {...register('name')}
                  error={!!errors.name}
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              {/* Phone */}
              <div>
                <Label htmlFor="phone">Phone Number</Label>
                <Input
                  id="phone"
                  placeholder="e.g., 0712 345 678"
                  {...register('phone')}
                  error={!!errors.phone}
                />
                {errors.phone && (
                  <p className="text-sm text-red-500 mt-1">{errors.phone.message}</p>
                )}
              </div>

              {/* Email */}
              <div>
                <Label htmlFor="email">Email Address</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="customer@example.com"
                  {...register('email')}
                  error={!!errors.email}
                />
                {errors.email && (
                  <p className="text-sm text-red-500 mt-1">{errors.email.message}</p>
                )}
              </div>

              {/* Address */}
              <div className="md:col-span-2">
                <Label htmlFor="address">Physical Address</Label>
                <Textarea
                  id="address"
                  placeholder="Street, building, area..."
                  rows={2}
                  {...register('address')}
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Credit Settings */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Credit Settings</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Credit Limit */}
              <div>
                <Label htmlFor="credit_limit">Credit Limit</Label>
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                    KES
                  </span>
                  <Input
                    id="credit_limit"
                    type="number"
                    step="100"
                    min="0"
                    className="pl-12"
                    {...register('credit_limit', { valueAsNumber: true })}
                    error={!!errors.credit_limit}
                  />
                </div>
                {errors.credit_limit && (
                  <p className="text-sm text-red-500 mt-1">{errors.credit_limit.message}</p>
                )}
                <p className="text-xs text-gray-500 mt-1">
                  Set to 0 to disable credit for this customer
                </p>
              </div>

              {/* Customer Type */}
              <div>
                <Label htmlFor="type">Customer Type</Label>
                <SelectSimple
                  id="type"
                  options={CUSTOMER_TYPE_OPTIONS}
                  value={customerType}
                  onChange={(value) => setValue('type', value as 'retail' | 'wholesale')}
                />
              </div>
            </div>

            {/* Credit Info Display */}
            {creditLimit > 0 && (
              <div className="bg-blue-50 rounded-md p-3">
                <p className="text-sm text-blue-700">
                  Customer will be eligible for credit purchases up to KES {creditLimit.toLocaleString()}
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Additional Information */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Additional Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Notes */}
            <div>
              <Label htmlFor="notes">Notes</Label>
              <Textarea
                id="notes"
                placeholder="Any additional notes about this customer..."
                rows={3}
                {...register('notes')}
              />
            </div>

            {/* Is Active */}
            <div className="flex items-center gap-6">
              <Checkbox
                id="is_active"
                label="Customer is active (can make purchases)"
                checked={isActive}
                onCheckedChange={(checked) => setValue('is_active', checked)}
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
            {isEditMode ? 'Update Customer' : 'Add Customer'}
          </Button>
        </DialogFooter>
      </form>
    </Dialog>
  );
}

export default CustomerForm;
