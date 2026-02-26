/**
 * Notification Settings Page
 *
 * Allows users to configure notification preferences including
 * email notifications, low stock alerts, daily summaries, etc.
 *
 * WHY: A dedicated notification settings page gives users control
 * over how and when they receive alerts and updates.
 */

'use client';

import * as React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { settingsAPI } from '@/lib/api-client';
import type { NotificationSettings, NotificationSettingsFormData } from '@/lib/types/settings';
import { notificationSettingsToFormData, DEFAULT_NOTIFICATION_SETTINGS } from '@/lib/types/settings';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  Bell,
  Mail,
  Package,
  FileText,
  DollarSign,
  AlertCircle,
  Check,
  Clock,
} from 'lucide-react';

/**
 * Notification settings form validation schema
 */
const notificationSettingsSchema = z.object({
  email_notifications: z.boolean(),
  low_stock_alerts: z.boolean(),
  low_stock_threshold: z.number().min(1, 'Threshold must be at least 1').max(1000),
  daily_summary: z.boolean(),
  daily_summary_time: z.string().regex(/^([01]?[0-9]|2[0-3]):[0-5][0-9]$/, 'Invalid time format'),
  payment_notifications: z.boolean(),
});

type NotificationSettingsFormValues = z.infer<typeof notificationSettingsSchema>;

export default function NotificationSettingsPage() {
  const queryClient = useQueryClient();

  // State
  const [error, setError] = React.useState<string | null>(null);
  const [success, setSuccess] = React.useState(false);

  // Fetch notification settings
  const { data: settingsData, isLoading } = useQuery({
    queryKey: ['notification-settings'],
    queryFn: () => settingsAPI.getNotificationSettings(),
  });

  const settings = settingsData?.data as NotificationSettings | undefined;

  // Form setup
  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors, isDirty },
  } = useForm<NotificationSettingsFormValues>({
    resolver: zodResolver(notificationSettingsSchema),
    defaultValues: DEFAULT_NOTIFICATION_SETTINGS,
  });

  // Update form when data is loaded
  React.useEffect(() => {
    if (settings) {
      reset(notificationSettingsToFormData(settings));
    }
  }, [settings, reset]);

  // Watch form values
  const emailNotifications = watch('email_notifications');
  const lowStockAlerts = watch('low_stock_alerts');
  const dailySummary = watch('daily_summary');
  const paymentNotifications = watch('payment_notifications');

  // Update settings mutation
  const updateMutation = useMutation({
    mutationFn: (data: Record<string, unknown>) => settingsAPI.updateNotificationSettings(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification-settings'] });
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
  const onSubmit = (data: NotificationSettingsFormValues) => {
    setError(null);
    setSuccess(false);
    updateMutation.mutate({
      email_notifications: data.email_notifications,
      low_stock_alerts: data.low_stock_alerts,
      low_stock_threshold: Number(data.low_stock_threshold),
      daily_summary: data.daily_summary,
      daily_summary_time: data.daily_summary_time,
      payment_notifications: data.payment_notifications,
    });
  };

  if (isLoading) {
    return (
      <PageWrapper title="Notification Settings" breadcrumbs={[{ label: 'Settings', href: '/settings' }, { label: 'Notifications' }]}>
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      title="Notification Settings"
      description="Configure how you receive alerts and updates"
      breadcrumbs={[{ label: 'Settings', href: '/settings' }, { label: 'Notifications' }]}
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 max-w-3xl">
        {/* Success alert */}
        {success && (
          <Alert variant="success">
            <Check className="h-4 w-4" />
            <AlertDescription>
              Notification settings updated successfully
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

        {/* Email Notifications */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Mail className="h-5 w-5 text-gray-400" />
              Email Notifications
            </CardTitle>
            <CardDescription>
              Control which notifications are sent to your email
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-start gap-3">
              <Checkbox
                id="email_notifications"
                label="Enable email notifications"
                checked={emailNotifications}
                onCheckedChange={(checked) => setValue('email_notifications', checked, { shouldDirty: true })}
              />
            </div>
            <p className="text-sm text-gray-500 ml-8">
              When enabled, you will receive important notifications via email
            </p>
          </CardContent>
        </Card>

        {/* Low Stock Alerts */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Package className="h-5 w-5 text-gray-400" />
              Low Stock Alerts
            </CardTitle>
            <CardDescription>
              Get notified when products are running low
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-start gap-3">
              <Checkbox
                id="low_stock_alerts"
                label="Enable low stock alerts"
                checked={lowStockAlerts}
                onCheckedChange={(checked) => setValue('low_stock_alerts', checked, { shouldDirty: true })}
              />
            </div>

            {lowStockAlerts && (
              <div className="ml-8 mt-4 space-y-2">
                <Label htmlFor="low_stock_threshold">Alert Threshold</Label>
                <div className="flex items-center gap-2">
                  <Input
                    id="low_stock_threshold"
                    type="number"
                    min="1"
                    max="1000"
                    className="w-32"
                    {...register('low_stock_threshold', { valueAsNumber: true })}
                    error={!!errors.low_stock_threshold}
                  />
                  <span className="text-sm text-gray-500">units</span>
                </div>
                {errors.low_stock_threshold && (
                  <p className="text-sm text-red-500">{errors.low_stock_threshold.message}</p>
                )}
                <p className="text-sm text-gray-500">
                  You will be alerted when a product's stock falls below this number
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Daily Summary */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <FileText className="h-5 w-5 text-gray-400" />
              Daily Summary
            </CardTitle>
            <CardDescription>
              Receive a daily summary of your business performance
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-start gap-3">
              <Checkbox
                id="daily_summary"
                label="Enable daily summary"
                checked={dailySummary}
                onCheckedChange={(checked) => setValue('daily_summary', checked, { shouldDirty: true })}
              />
            </div>

            {dailySummary && (
              <div className="ml-8 mt-4 space-y-2">
                <Label htmlFor="daily_summary_time">Summary Time</Label>
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4 text-gray-400" />
                  <Input
                    id="daily_summary_time"
                    type="time"
                    className="w-32"
                    {...register('daily_summary_time')}
                    error={!!errors.daily_summary_time}
                  />
                </div>
                {errors.daily_summary_time && (
                  <p className="text-sm text-red-500">{errors.daily_summary_time.message}</p>
                )}
                <p className="text-sm text-gray-500">
                  The summary will be sent daily at this time
                </p>
              </div>
            )}

            {dailySummary && (
              <div className="bg-blue-50 rounded-md p-3 ml-8">
                <p className="text-sm text-blue-700">
                  The daily summary includes: total sales, top products, low stock alerts, and payment summaries.
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Payment Notifications */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-gray-400" />
              Payment Notifications
            </CardTitle>
            <CardDescription>
              Get notified about payment events
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-start gap-3">
              <Checkbox
                id="payment_notifications"
                label="Enable payment notifications"
                checked={paymentNotifications}
                onCheckedChange={(checked) => setValue('payment_notifications', checked, { shouldDirty: true })}
              />
            </div>
            <p className="text-sm text-gray-500 ml-8">
              Receive notifications for M-Pesa payments, credit payments, and large transactions
            </p>
          </CardContent>
        </Card>

        {/* Summary Preview */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Bell className="h-5 w-5 text-gray-400" />
              Current Settings Summary
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="flex items-center justify-between py-2 border-b border-gray-100">
                <span className="text-sm text-gray-600">Email Notifications</span>
                <span className={`text-sm font-medium ${emailNotifications ? 'text-green-600' : 'text-gray-400'}`}>
                  {emailNotifications ? 'Enabled' : 'Disabled'}
                </span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-gray-100">
                <span className="text-sm text-gray-600">Low Stock Alerts</span>
                <span className={`text-sm font-medium ${lowStockAlerts ? 'text-green-600' : 'text-gray-400'}`}>
                  {lowStockAlerts ? `Enabled (${watch('low_stock_threshold')} units)` : 'Disabled'}
                </span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-gray-100">
                <span className="text-sm text-gray-600">Daily Summary</span>
                <span className={`text-sm font-medium ${dailySummary ? 'text-green-600' : 'text-gray-400'}`}>
                  {dailySummary ? `Enabled (${watch('daily_summary_time')})` : 'Disabled'}
                </span>
              </div>
              <div className="flex items-center justify-between py-2">
                <span className="text-sm text-gray-600">Payment Notifications</span>
                <span className={`text-sm font-medium ${paymentNotifications ? 'text-green-600' : 'text-gray-400'}`}>
                  {paymentNotifications ? 'Enabled' : 'Disabled'}
                </span>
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
