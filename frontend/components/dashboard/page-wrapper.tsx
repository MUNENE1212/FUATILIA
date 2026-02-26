/**
 * PageWrapper Component
 *
 * A consistent page wrapper for dashboard pages.
 * Features:
 * - Consistent page header with title
 * - Breadcrumb navigation
 * - Action buttons area
 * - Proper spacing
 *
 * WHY: Standardized page layout ensures visual consistency
 * across all dashboard pages and reduces boilerplate code.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';
import { getBreadcrumbs, type NavigationItem } from '@/lib/navigation';
import { ChevronRight, Home } from 'lucide-react';

interface PageWrapperProps {
  /** Page title displayed in the header */
  title: string;
  /** Optional page description/subtitle */
  description?: string;
  /** Action buttons to display in the header */
  actions?: React.ReactNode;
  /** Breadcrumb items (auto-generated if not provided) */
  breadcrumbs?: { label: string; href?: string }[];
  /** Whether to show breadcrumbs (default: true) */
  showBreadcrumbs?: boolean;
  /** Additional content to render above the main content */
  headerContent?: React.ReactNode;
  /** Children content */
  children: React.ReactNode;
  /** Additional className for the container */
  className?: string;
  /** Whether to use full-width layout */
  fullWidth?: boolean;
}

/**
 * PageWrapper component providing consistent layout for dashboard pages.
 */
export function PageWrapper({
  title,
  description,
  actions,
  breadcrumbs: customBreadcrumbs,
  showBreadcrumbs = true,
  headerContent,
  children,
  className,
  fullWidth = false,
}: PageWrapperProps) {
  const pathname = usePathname();

  // Generate breadcrumbs from navigation config if not provided
  const autoBreadcrumbs = React.useMemo(() => {
    const navBreadcrumbs = getBreadcrumbs(pathname);
    return navBreadcrumbs.map((item: NavigationItem) => ({
      label: item.label,
      href: item.href,
    }));
  }, [pathname]);

  const breadcrumbs = customBreadcrumbs || autoBreadcrumbs;

  return (
    <div className={cn('flex flex-col min-h-full', className)}>
      {/* Page header */}
      <header className="bg-white border-b border-gray-200">
        <div className={cn('px-4 sm:px-6 lg:px-8', !fullWidth && 'max-w-7xl mx-auto')}>
          {/* Breadcrumbs */}
          {showBreadcrumbs && breadcrumbs.length > 0 && (
            <nav aria-label="Breadcrumb" className="py-3">
              <ol className="flex items-center gap-2 text-sm">
                <li>
                  <Link
                    href="/dashboard"
                    className="text-gray-400 hover:text-gray-600 transition-colors"
                    aria-label="Home"
                  >
                    <Home className="h-4 w-4" />
                  </Link>
                </li>
                {breadcrumbs.map((crumb, index) => (
                  <li key={index} className="flex items-center gap-2">
                    <ChevronRight className="h-4 w-4 text-gray-300" aria-hidden="true" />
                    {crumb.href && index < breadcrumbs.length - 1 ? (
                      <Link
                        href={crumb.href}
                        className="text-gray-500 hover:text-indigo-600 transition-colors"
                      >
                        {crumb.label}
                      </Link>
                    ) : (
                      <span
                        className="text-gray-900 font-medium"
                        aria-current="page"
                      >
                        {crumb.label}
                      </span>
                    )}
                  </li>
                ))}
              </ol>
            </nav>
          )}

          {/* Title and actions row */}
          <div className="py-4 sm:flex sm:items-center sm:justify-between sm:gap-4">
            <div className="flex-1 min-w-0">
              <h1 className="text-2xl font-bold text-gray-900 truncate">
                {title}
              </h1>
              {description && (
                <p className="mt-1 text-sm text-gray-500">{description}</p>
              )}
            </div>
            {actions && (
              <div className="mt-4 flex items-center gap-3 sm:mt-0 flex-shrink-0">
                {actions}
              </div>
            )}
          </div>

          {/* Additional header content */}
          {headerContent}
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 py-6">
        <div className={cn('px-4 sm:px-6 lg:px-8', !fullWidth && 'max-w-7xl mx-auto')}>
          {children}
        </div>
      </main>
    </div>
  );
}

/**
 * PageSection component for creating consistent sections within a page.
 * Useful for breaking up content into logical groups.
 */
interface PageSectionProps {
  /** Section title */
  title?: string;
  /** Section description */
  description?: string;
  /** Action buttons for the section */
  actions?: React.ReactNode;
  /** Children content */
  children: React.ReactNode;
  /** Additional className */
  className?: string;
  /** Whether to remove default padding */
  noPadding?: boolean;
}

export function PageSection({
  title,
  description,
  actions,
  children,
  className,
  noPadding = false,
}: PageSectionProps) {
  return (
    <section className={cn('mb-8 last:mb-0', className)}>
      {(title || description || actions) && (
        <div className="mb-4 flex items-start justify-between gap-4">
          <div>
            {title && (
              <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
            )}
            {description && (
              <p className="mt-1 text-sm text-gray-500">{description}</p>
            )}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className={cn(!noPadding && 'p-6 bg-white rounded-lg border border-gray-200 shadow-sm')}>
        {children}
      </div>
    </section>
  );
}

/**
 * EmptyState component for displaying when there's no content.
 */
interface EmptyStateProps {
  /** Icon to display */
  icon?: React.ComponentType<{ className?: string }>;
  /** Title text */
  title: string;
  /** Description text */
  description?: string;
  /** Action button */
  action?: React.ReactNode;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
      {Icon && (
        <div className="rounded-full bg-gray-100 p-4 mb-4">
          <Icon className="h-8 w-8 text-gray-400" />
        </div>
      )}
      <h3 className="text-lg font-medium text-gray-900 mb-2">{title}</h3>
      {description && (
        <p className="text-sm text-gray-500 max-w-sm mb-6">{description}</p>
      )}
      {action}
    </div>
  );
}

/**
 * PageHeader component for pages that need a custom header layout.
 * Can be used standalone without PageWrapper for more control.
 */
interface PageHeaderProps {
  title: string;
  description?: string;
  breadcrumbs?: { label: string; href?: string }[];
  actions?: React.ReactNode;
  showBreadcrumbs?: boolean;
  children?: React.ReactNode;
}

export function PageHeader({
  title,
  description,
  breadcrumbs,
  actions,
  showBreadcrumbs = true,
  children,
}: PageHeaderProps) {
  const pathname = usePathname();

  const autoBreadcrumbs = React.useMemo(() => {
    const navBreadcrumbs = getBreadcrumbs(pathname);
    return navBreadcrumbs.map((item: NavigationItem) => ({
      label: item.label,
      href: item.href,
    }));
  }, [pathname]);

  const displayBreadcrumbs = breadcrumbs || autoBreadcrumbs;

  return (
    <header className="bg-white border-b border-gray-200">
      <div className="px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        {showBreadcrumbs && displayBreadcrumbs.length > 0 && (
          <nav aria-label="Breadcrumb" className="py-3">
            <ol className="flex items-center gap-2 text-sm">
              <li>
                <Link
                  href="/dashboard"
                  className="text-gray-400 hover:text-gray-600"
                  aria-label="Home"
                >
                  <Home className="h-4 w-4" />
                </Link>
              </li>
              {displayBreadcrumbs.map((crumb, index) => (
                <li key={index} className="flex items-center gap-2">
                  <ChevronRight className="h-4 w-4 text-gray-300" />
                  {crumb.href && index < displayBreadcrumbs.length - 1 ? (
                    <Link
                      href={crumb.href}
                      className="text-gray-500 hover:text-indigo-600"
                    >
                      {crumb.label}
                    </Link>
                  ) : (
                    <span className="text-gray-900 font-medium" aria-current="page">
                      {crumb.label}
                    </span>
                  )}
                </li>
              ))}
            </ol>
          </nav>
        )}

        <div className="py-4 sm:flex sm:items-center sm:justify-between sm:gap-4">
          <div className="flex-1 min-w-0">
            <h1 className="text-2xl font-bold text-gray-900 truncate">{title}</h1>
            {description && (
              <p className="mt-1 text-sm text-gray-500">{description}</p>
            )}
          </div>
          {actions && (
            <div className="mt-4 flex items-center gap-3 sm:mt-0 flex-shrink-0">
              {actions}
            </div>
          )}
        </div>

        {children}
      </div>
    </header>
  );
}

export default PageWrapper;
