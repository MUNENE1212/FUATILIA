/**
 * Business Settings Page
 *
 * Allows users to configure business details including name, logo,
 * address, currency, tax rates, and receipt customization.
 *
 * WHY: A dedicated business settings page centralizes all business
 * configuration options for easy management.
 */

'use client';

import * as React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { settingsAPI } from '@/lib/api-client';
import type { BusinessSettings, BusinessSettingsFormData } from '@/lib/types/settings';
import {
  businessSettingsToFormData,
  CURRENCY_OPTIONS,
} from '@/lib/types/settings';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { SelectSimple } from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  Building2,
  MapPin,
  Phone,
  Mail,
  FileText,
  DollarSign,
  Percent,
  Camera,
  AlertCircle,
  Check,
  Receipt,
} from 'lucide-react';

/**
 * Business settings form validation schema
 */
const businessSettingsSchema = z.object({
  name: z.string().min(1, 'Business name is required').max(255),
  address: z.string().max(500).optional().or(z.literal('')),
  phone: z.string().max(50).optional().or(z.literal('')),
  email: z.string().email('Invalid email address').max(255).optional().or(z.literal('')),
  tax_id: z.string().max(100).optional().or(z.literal('')),
  currency: z.string().min(1, 'Currency is required'),
  tax_rate: z.number().min(0, 'Tax rate must be non-negative').max(100, 'Tax rate cannot exceed 100%'),
  tax_enabled: z.boolean(),
  receipt_header: z.string().max(500).optional().or(z.literal('')),
  receipt_footer: z.string().max(500).optional().or(z.literal('')),
  receipt_show_logo: z.boolean(),
});

type BusinessSettingsFormValues = z.infer<typeof businessSettingsSchema>;

export default function BusinessSettingsPage() {
  const queryClient = useQueryClient();

  // State
  const [error, setError] = React.useState<string | null>(null);
  const [success, setSuccess] = React.useState(false);

  // Fetch business settings
  const { data: settingsData, isLoading } = useQuery({
    queryKey: ['business-settings'],
    queryFn: () => settingsAPI.getBusinessSettings(),
  });

  const settings = settingsData?.data as BusinessSettings | undefined;

  // Form setup
  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors, isDirty },
  } = useForm<BusinessSettingsFormValues>({
    resolver: zodResolver(businessSettingsSchema),
    defaultValues: {
      name: '',
      address: '',
      phone: '',
      email: '',
      tax_id: '',
      currency: 'KES',
      tax_rate: 16,
      tax_enabled: true,
      receipt_header: '',
      receipt_footer: 'Thank you for your business!',
      receipt_show_logo: true,
    },
  });

  // Update form when data is loaded
  React.useEffect(() => {
    if (settings) {
      reset(businessSettingsToFormData(settings));
    }
  }, [settings, reset]);

  // Watch form values
  const taxEnabled = watch('tax_enabled');
  const taxRate = watch('tax_rate');
  const currency = watch('currency');
  const receiptShowLogo = watch('receipt_show_logo');

  // Update settings mutation
  const updateMutation = useMutation({
    mutationFn: (data: Record<string, unknown>) => settingsAPI.updateBusinessSettings(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['business-settings'] });
      setSuccess(true);
      setError(null);
      setTimeout(() => setSuccess(false), 3000);
    },
    onError: (error: Error) => {
      setError(error.message || 'Failed to update settings');
      setSuccess(false);
    },
  });

  // Handle form submission
  const onSubmit = (data: BusinessSettingsFormValues) => {
    setError(null);
    setSuccess(false);
    updateMutation.mutate({
      name: data.name.trim(),
      address: data.address?.trim() || null,
      phone: data.phone?.trim() || null,
      email: data.email?.trim() || null,
      tax_id: data.tax_id?.trim() || null,
      currency: data.currency,
      tax_rate: Number(data.tax_rate),
      tax_enabled: data.tax_enabled,
      receipt_header: data.receipt_header?.trim() || null,
      receipt_footer: data.receipt_footer?.trim() || null,
      receipt_show_logo: data.receipt_show_logo,
    });
  };

  // Get currency symbol
  const getCurrencySymbol = (currencyCode: string): string => {
    const symbols: Record<string, string> = {
      KES: 'KES',
      USD: '$',
      EUR: '€',
      GBP: '£',
      UGX: 'UGX',
      TZS: 'TZS',
    };
    return symbols[currencyCode] || currencyCode;
  };

  if (isLoading) {
    return (
      <PageWrapper title="Business Settings" breadcrumbs={[{ label: 'Settings', href: '/settings' }, { label: 'Business' }]}>
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      title="Business Settings"
      description="Configure your business details and preferences"
      breadcrumbs={[{ label: 'Settings', href: '/settings' }, { label: 'Business' }]}
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 max-w-3xl">
        {/* Success alert */}
        {success && (
          <Alert variant="success">
            <Check className="h-4 w-4" />
            <AlertDescription>
              Business settings updated successfully
            </AlertDescription>
          </Alert>
        )}

        {/* Error alert */}
        {error && (
          <Alert variant="error">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Business Information */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Building2 className="h-5 w-5 text-gray-400" />
              Business Information
            </CardTitle>
            <CardDescription>
              Basic information about your business
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Business Logo */}
            <div>
              <Label>Business Logo</Label>
              <div className="flex items-center gap-4 mt-2">
                <div className="h-16 w-16 rounded-lg bg-gray-100 flex items-center justify-center overflow-hidden border border-gray-200">
                  {settings?.logo_url ? (
                    <img
                      src={settings.logo_url}
                      alt="Business logo"
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <Building2 className="h-8 w-8 text-gray-400" />
                  )}
                </div>
                <div className="space-y-2">
                  <Button variant="outline" type="button" size="sm">
                    <Camera className="h-4 w-4 mr-2" />
                    Upload Logo
                  </Button>
                  <p className="text-xs text-gray-500">
                    PNG, JPG or SVG. Max size 1MB.
                  </p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Business Name */}
              <div className="md:col-span-2">
                <Label htmlFor="name">Business Name *</Label>
                <Input
                  id="name"
                  placeholder="Your business name"
                  {...register('name')}
                  error={!!errors.name}
                />
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              {/* Address */}
              <div className="md:col-span-2">
                <Label htmlFor="address">Physical Address</Label>
                <div className="relative mt-1">
                  <MapPin className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
                  <Textarea
                    id="address"
                    placeholder="Street, building, area, city..."
                    rows={2}
                    className="pl-10"
                    {...register('address')}
                  />
                </div>
              </div>

              {/* Phone */}
              <div>
                <Label htmlFor="phone">Phone Number</Label>
                <div className="relative mt-1">
                  <Phone className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    id="phone"
                    placeholder="e.g., 0712 345 678"
                    className="pl-10"
                    {...register('phone')}
                  />
                </div>
              </div>

              {/* Email */}
              <div>
                <Label htmlFor="email">Email Address</Label>
                <div className="relative mt-1">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    id="email"
                    type="email"
                    placeholder="business@example.com"
                    className="pl-10"
                    {...register('email')}
                    error={!!errors.email}
                  />
                </div>
                {errors.email && (
                  <p className="text-sm text-red-500 mt-1">{errors.email.message}</p>
                )}
              </div>

              {/* Tax ID */}
              <div className="md:col-span-2">
                <Label htmlFor="tax_id">Tax Identification Number (PIN)</Label>
                <div className="relative mt-1">
                  <FileText className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    id="tax_id"
                    placeholder="e.g., P051234567X"
                    className="pl-10"
                    {...register('tax_id')}
                  />
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  Your tax PIN for VAT compliance
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Currency and Tax Settings */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-gray-400" />
              Currency and Tax
            </CardTitle>
            <CardDescription>
              Configure currency and tax settings for transactions
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Currency */}
              <div>
                <Label htmlFor="currency">Default Currency</Label>
                <SelectSimple
                  id="currency"
                  options={CURRENCY_OPTIONS}
                  value={currency}
                  onChange={(value) => setValue('currency', value, { shouldDirty: true })}
                />
              </div>

              {/* Enable Tax */}
              <div className="flex items-end pb-2">
                <Checkbox
                  id="tax_enabled"
                  label="Enable tax calculation (VAT)"
                  checked={taxEnabled}
                  onCheckedChange={(checked) => setValue('tax_enabled', checked, { shouldDirty: true })}
                />
              </div>

              {/* Tax Rate */}
              {taxEnabled && (
                <div>
                  <Label htmlFor="tax_rate">Tax Rate (%)</Label>
                  <div className="relative mt-1">
                    <Percent className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                    <Input
                      id="tax_rate"
                      type="number"
                      step="0.1"
                      min="0"
                      max="100"
                      className="pl-10"
                      {...register('tax_rate', { valueAsNumber: true })}
                      error={!!errors.tax_rate}
                    />
                  </div>
                  {errors.tax_rate && (
                    <p className="text-sm text-red-500 mt-1">{errors.tax_rate.message}</p>
                  )}
                  <p className="text-xs text-gray-500 mt-1">
                    Standard VAT rate in Kenya is 16%
                  </p>
                </div>
              )}
            </div>

            {/* Tax Preview */}
            {taxEnabled && (
              <div className="bg-blue-50 rounded-md p-3">
                <p className="text-sm text-blue-700">
                  Tax Preview: A {getCurrencySymbol(currency)} 1,000 sale will include{' '}
                  {getCurrencySymbol(currency)} {(1000 * (taxRate || 0) / 100).toFixed(2)} tax
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Receipt Settings */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Receipt className="h-5 w-5 text-gray-400" />
              Receipt Settings
            </CardTitle>
            <CardDescription>
              Customize how receipts appear
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Show Logo */}
            <div className="flex items-center gap-2">
              <Checkbox
                id="receipt_show_logo"
                label="Show business logo on receipts"
                checked={receiptShowLogo}
                onCheckedChange={(checked) => setValue('receipt_show_logo', checked, { shouldDirty: true })}
              />
            </div>

            {/* Receipt Header */}
            <div>
              <Label htmlFor="receipt_header">Receipt Header</Label>
              <Textarea
                id="receipt_header"
                placeholder="Optional header text to display at the top of receipts..."
                rows={2}
                {...register('receipt_header')}
              />
              <p className="text-xs text-gray-500 mt-1">
                Optional text displayed at the top of each receipt
              </p>
            </div>

            {/* Receipt Footer */}
            <div>
              <Label htmlFor="receipt_footer">Receipt Footer</Label>
              <Textarea
                id="receipt_footer"
                placeholder="Thank you message or business slogan..."
                rows={2}
                {...register('receipt_footer')}
              />
              <p className="text-xs text-gray-500 mt-1">
                Text displayed at the bottom of each receipt
              </p>
            </div>

            {/* Receipt Preview */}
            <div className="border border-gray-200 rounded-lg p-4 bg-gray-50">
              <p className="text-xs text-gray-500 mb-2">Receipt Preview:</p>
              <div className="bg-white p-4 rounded border border-dashed border-gray-300 text-center">
                {receiptShowLogo && (
                  <div className="h-8 w-8 mx-auto mb-2 bg-gray-100 rounded flex items-center justify-center">
                    <Building2 className="h-4 w-4 text-gray-400" />
                  </div>
                )}
                {watch('receipt_header') && (
                  <p className="text-xs text-gray-600 mb-2">{watch('receipt_header')}</p>
                )}
                <p className="font-semibold text-sm">{watch('name') || 'Business Name'}</p>
                <p className="text-xs text-gray-500">---</p>
                <p className="text-xs text-gray-400">Receipt content here...</p>
                <p className="text-xs text-gray-500 mt-2">---</p>
                <p className="text-xs text-gray-600">{watch('receipt_footer') || 'Thank you for your business!'}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Save Button */}
        <div className="flex justify-end">
          <Button
            type="submit"
            disabled={!isDirty}
            isLoading={updateMutation.isPending}
          >
            Save Changes
          </Button>
        </div>
      </form>
    </PageWrapper>
  );
}
