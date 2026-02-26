/**
 * User Form Component
 *
 * Form for creating and editing users with comprehensive fields
 * for contact info, role assignment, and password management.
 *
 * WHY: A unified user form ensures consistent data entry
 * and validation across create and edit operations.
 */

'use client';

import * as React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQueryClient } from '@tanstack/react-query';
import { settingsAPI } from '@/lib/api-client';
import type { User, UserRole } from '@/lib/types/settings';
import {
  DEFAULT_USER_FORM,
  userToFormData,
} from '@/lib/types/settings';
import {
  Dialog,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { SelectSimple } from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  AlertCircle,
  Eye,
  EyeOff,
  Lock,
  User as UserIcon,
  Mail,
  Phone,
} from 'lucide-react';

/**
 * User form validation schema
 */
const userFormSchema = z.object({
  name: z.string().min(1, 'Name is required').max(255),
  email: z.string().email('Invalid email address').max(255),
  phone: z.string().max(50).optional().or(z.literal('')),
  role: z.enum(['admin', 'manager', 'cashier']),
  password: z.string().optional(),
  password_confirm: z.string().optional(),
  is_active: z.boolean(),
}).refine((data) => {
  // If password is provided, it must be at least 8 characters
  if (data.password && data.password.length > 0) {
    return data.password.length >= 8;
  }
  return true;
}, {
  message: 'Password must be at least 8 characters',
  path: ['password'],
}).refine((data) => {
  // If password is provided, password_confirm must match
  if (data.password && data.password.length > 0) {
    return data.password === data.password_confirm;
  }
  return true;
}, {
  message: 'Passwords do not match',
  path: ['password_confirm'],
});

type UserFormValues = z.infer<typeof userFormSchema>;

interface UserFormProps {
  /** User to edit (null for create mode) */
  user?: User | null;
  /** Whether the form is in a modal/dialog */
  isOpen: boolean;
  /** Callback when form closes */
  onClose: () => void;
  /** Callback after successful save */
  onSuccess?: (user: User) => void;
}

/**
 * Role options for the select dropdown
 */
const ROLE_OPTIONS = [
  { value: 'admin', label: 'Admin - Full access to all features' },
  { value: 'manager', label: 'Manager - Access to most features' },
  { value: 'cashier', label: 'Cashier - POS and basic operations' },
];

/**
 * User Form component for creating and editing users.
 */
export function UserForm({
  user,
  isOpen,
  onClose,
  onSuccess,
}: UserFormProps) {
  const queryClient = useQueryClient();
  const [error, setError] = React.useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [showPassword, setShowPassword] = React.useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = React.useState(false);
  const isEditMode = !!user;

  // Form setup
  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors, isDirty },
  } = useForm<UserFormValues>({
    resolver: zodResolver(userFormSchema),
    defaultValues: user
      ? userToFormData(user)
      : DEFAULT_USER_FORM,
  });

  // Reset form when user changes
  React.useEffect(() => {
    if (isOpen) {
      reset(user ? userToFormData(user) : DEFAULT_USER_FORM);
      setError(null);
      setShowPassword(false);
      setShowConfirmPassword(false);
    }
  }, [user, isOpen, reset]);

  // Watch form values for display
  const isActive = watch('is_active');
  const userRole = watch('role');
  const password = watch('password');

  // Handle form submission
  const onSubmit = async (data: UserFormValues) => {
    setIsSubmitting(true);
    setError(null);

    try {
      // Prepare API data
      const apiData: Record<string, unknown> = {
        name: data.name.trim(),
        email: data.email.trim().toLowerCase(),
        phone: data.phone?.trim() || null,
        role: data.role,
        is_active: data.is_active,
      };

      // Only include password for new users or if provided for edit
      if (!isEditMode || (data.password && data.password.length > 0)) {
        apiData.password = data.password;
      }

      let response;
      if (isEditMode && user) {
        response = await settingsAPI.updateUser(user.id, apiData);
      } else {
        // For new users, password is required
        if (!data.password || data.password.length === 0) {
          setError('Password is required for new users');
          setIsSubmitting(false);
          return;
        }
        response = await settingsAPI.createUser(apiData);
      }

      // Invalidate relevant queries
      queryClient.invalidateQueries({ queryKey: ['users'] });

      onSuccess?.(response.data);
      onClose();
    } catch (err) {
      const errorMessage = err instanceof Error
        ? err.message
        : `Failed to ${isEditMode ? 'update' : 'create'} user`;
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
      title={isEditMode ? 'Edit User' : 'Add New User'}
      description={isEditMode
        ? 'Update user information and permissions'
        : 'Create a new team member account'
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

        {/* User Information */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">User Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Name */}
              <div className="md:col-span-2">
                <Label htmlFor="name">Full Name *</Label>
                <div className="relative mt-1">
                  <UserIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    id="name"
                    placeholder="Enter user's full name"
                    className="pl-10"
                    {...register('name')}
                    error={!!errors.name}
                  />
                </div>
                {errors.name && (
                  <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
                )}
              </div>

              {/* Email */}
              <div>
                <Label htmlFor="email">Email Address *</Label>
                <div className="relative mt-1">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    id="email"
                    type="email"
                    placeholder="user@example.com"
                    className="pl-10"
                    {...register('email')}
                    error={!!errors.email}
                  />
                </div>
                {errors.email && (
                  <p className="text-sm text-red-500 mt-1">{errors.email.message}</p>
                )}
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
            </div>
          </CardContent>
        </Card>

        {/* Role and Permissions */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Role and Permissions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Role */}
            <div>
              <Label htmlFor="role">User Role *</Label>
              <SelectSimple
                id="role"
                options={ROLE_OPTIONS}
                value={userRole}
                onChange={(value) => setValue('role', value as UserRole, { shouldDirty: true })}
              />
              <p className="text-xs text-gray-500 mt-2">
                {userRole === 'admin' && 'Admins have full access to all features including user management.'}
                {userRole === 'manager' && 'Managers can access most features except user management.'}
                {userRole === 'cashier' && 'Cashiers have access to POS and basic operations.'}
              </p>
            </div>

            {/* Is Active */}
            <div className="flex items-center gap-6 pt-2">
              <Checkbox
                id="is_active"
                label="User is active (can log in)"
                checked={isActive}
                onCheckedChange={(checked) => setValue('is_active', checked, { shouldDirty: true })}
              />
            </div>
          </CardContent>
        </Card>

        {/* Password Section */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">
              {isEditMode ? 'Change Password (Optional)' : 'Set Password'}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {!isEditMode && (
              <Alert variant="info">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  The user will receive an email with their login credentials.
                </AlertDescription>
              </Alert>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Password */}
              <div className={isEditMode ? 'md:col-span-2' : ''}>
                <Label htmlFor="password">
                  {isEditMode ? 'New Password' : 'Password *'}
                </Label>
                <div className="relative mt-1">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    placeholder={isEditMode ? 'Leave blank to keep current' : 'Enter password'}
                    className="pl-10 pr-10"
                    {...register('password')}
                    error={!!errors.password}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  >
                    {showPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </button>
                </div>
                {errors.password && (
                  <p className="text-sm text-red-500 mt-1">{errors.password.message}</p>
                )}
                <p className="text-xs text-gray-500 mt-1">
                  Must be at least 8 characters
                </p>
              </div>

              {/* Confirm Password */}
              <div className={isEditMode ? 'md:col-span-2' : ''}>
                <Label htmlFor="password_confirm">Confirm Password</Label>
                <div className="relative mt-1">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    id="password_confirm"
                    type={showConfirmPassword ? 'text' : 'password'}
                    placeholder="Confirm password"
                    className="pl-10 pr-10"
                    {...register('password_confirm')}
                    error={!!errors.password_confirm}
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  >
                    {showConfirmPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </button>
                </div>
                {errors.password_confirm && (
                  <p className="text-sm text-red-500 mt-1">{errors.password_confirm.message}</p>
                )}
              </div>
            </div>

            {/* Password strength indicator */}
            {password && password.length > 0 && (
              <div className="mt-2">
                <div className="flex gap-1">
                  {[1, 2, 3, 4].map((level) => (
                    <div
                      key={level}
                      className={`h-1 flex-1 rounded ${
                        password.length >= level * 2
                          ? level <= 1
                            ? 'bg-red-400'
                            : level <= 2
                            ? 'bg-orange-400'
                            : level <= 3
                            ? 'bg-yellow-400'
                            : 'bg-green-400'
                          : 'bg-gray-200'
                      }`}
                    />
                  ))}
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  {password.length < 8 && 'Password is too short'}
                  {password.length >= 8 && password.length < 12 && 'Password is acceptable'}
                  {password.length >= 12 && 'Password is strong'}
                </p>
              </div>
            )}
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
            {isEditMode ? 'Update User' : 'Add User'}
          </Button>
        </DialogFooter>
      </form>
    </Dialog>
  );
}

export default UserForm;
