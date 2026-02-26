/**
 * Register Page - SmartBiz v2
 *
 * User registration interface with comprehensive form validation.
 * Uses React Hook Form with Zod validation for robust form handling.
 *
 * Features:
 * - Business name, email, password fields
 * - Password confirmation validation
 * - Terms acceptance checkbox
 * - Client-side validation with Zod
 * - Loading states during submission
 * - Error display from API responses
 * - Responsive design (mobile-first)
 * - Accessible form controls
 */

'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { useAuth } from '@/lib/contexts/AuthContext';
import { registerSchema, type RegisterFormData } from '@/lib/validations/auth';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const [isLoading, setIsLoading] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
    watch,
    setValue,
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      business_name: '',
      email: '',
      password: '',
      confirm_password: '',
      accept_terms: false,
    },
  });

  // Watch accept_terms for checkbox controlled state
  const acceptTerms = watch('accept_terms');

  /**
   * Handle form submission
   * Validates input via Zod, then calls register API
   */
  const onSubmit = async (data: RegisterFormData) => {
    setIsLoading(true);
    setServerError(null);

    try {
      await registerUser({
        business_name: data.business_name,
        email: data.email,
        password: data.password,
      });
      // Redirect is handled by AuthContext
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } }; message?: string };
      setServerError(
        error.response?.data?.detail ||
        error.message ||
        'Registration failed. Please try again.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 py-12 px-4 sm:px-6 lg:px-8">
      <div className="w-full max-w-md space-y-8">
        {/* Logo and Header */}
        <div className="text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-lg bg-indigo-600">
            <span className="text-2xl font-bold text-white">SB</span>
          </div>
          <h1 className="mt-6 text-3xl font-bold tracking-tight text-gray-900">
            Create your account
          </h1>
          <p className="mt-2 text-sm text-gray-600">
            Already have an account?{' '}
            <Link
              href="/auth/login"
              className="font-medium text-indigo-600 hover:text-indigo-500 transition-colors"
            >
              Sign in
            </Link>
          </p>
        </div>

        {/* Register Card */}
        <Card>
          <CardHeader className="space-y-1">
            <CardTitle className="text-xl">Get started</CardTitle>
            <CardDescription>
              Enter your details to create your SmartBiz account
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              {/* Server Error Alert */}
              {serverError && (
                <Alert variant="error">
                  <AlertDescription>{serverError}</AlertDescription>
                </Alert>
              )}

              {/* Business Name Field */}
              <div className="space-y-2">
                <Label htmlFor="business_name">Business name</Label>
                <Input
                  id="business_name"
                  type="text"
                  autoComplete="organization"
                  placeholder="Your business name"
                  error={!!errors.business_name}
                  aria-describedby={errors.business_name ? 'business-name-error' : undefined}
                  {...register('business_name')}
                />
                {errors.business_name && (
                  <p id="business-name-error" className="text-sm text-red-600" role="alert">
                    {errors.business_name.message}
                  </p>
                )}
              </div>

              {/* Email Field */}
              <div className="space-y-2">
                <Label htmlFor="email">Email address</Label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@example.com"
                  error={!!errors.email}
                  aria-describedby={errors.email ? 'email-error' : undefined}
                  {...register('email')}
                />
                {errors.email && (
                  <p id="email-error" className="text-sm text-red-600" role="alert">
                    {errors.email.message}
                  </p>
                )}
              </div>

              {/* Password Field */}
              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  type="password"
                  autoComplete="new-password"
                  placeholder="Create a password"
                  error={!!errors.password}
                  aria-describedby={errors.password ? 'password-error' : 'password-hint'}
                  {...register('password')}
                />
                {errors.password ? (
                  <p id="password-error" className="text-sm text-red-600" role="alert">
                    {errors.password.message}
                  </p>
                ) : (
                  <p id="password-hint" className="text-xs text-gray-500">
                    Must be at least 8 characters with uppercase, lowercase, and number
                  </p>
                )}
              </div>

              {/* Confirm Password Field */}
              <div className="space-y-2">
                <Label htmlFor="confirm_password">Confirm password</Label>
                <Input
                  id="confirm_password"
                  type="password"
                  autoComplete="new-password"
                  placeholder="Confirm your password"
                  error={!!errors.confirm_password}
                  aria-describedby={errors.confirm_password ? 'confirm-password-error' : undefined}
                  {...register('confirm_password')}
                />
                {errors.confirm_password && (
                  <p id="confirm-password-error" className="text-sm text-red-600" role="alert">
                    {errors.confirm_password.message}
                  </p>
                )}
              </div>

              {/* Terms Checkbox */}
              <div className="space-y-2">
                <div className="flex items-start">
                  <Checkbox
                    id="accept_terms"
                    checked={acceptTerms}
                    onCheckedChange={(checked: boolean) => {
                      setValue('accept_terms', checked, { shouldValidate: true });
                    }}
                    aria-describedby={errors.accept_terms ? 'accept-terms-error' : undefined}
                  />
                  <label
                    htmlFor="accept_terms"
                    className="ml-2 text-sm text-gray-600 cursor-pointer"
                  >
                    I agree to the{' '}
                    <Link href="/terms" className="text-indigo-600 hover:text-indigo-500 underline">
                      Terms of Service
                    </Link>{' '}
                    and{' '}
                    <Link href="/privacy" className="text-indigo-600 hover:text-indigo-500 underline">
                      Privacy Policy
                    </Link>
                  </label>
                </div>
                {errors.accept_terms && (
                  <p id="accept-terms-error" className="text-sm text-red-600" role="alert">
                    {errors.accept_terms.message}
                  </p>
                )}
              </div>

              {/* Submit Button */}
              <Button
                type="submit"
                className="w-full"
                size="lg"
                isLoading={isLoading}
              >
                Create account
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
