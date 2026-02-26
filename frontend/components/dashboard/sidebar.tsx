/**
 * Sidebar Component
 *
 * A responsive sidebar navigation component for the dashboard.
 * Features:
 * - Logo/branding at top
 * - Navigation items from centralized config
 * - Active state highlighting
 * - Collapsible on desktop (icon-only mode)
 * - Overlay mode on mobile
 * - Logout button at bottom
 *
 * WHY: A consistent sidebar provides users with clear navigation
 * and context about their location in the application.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import {
  mainNavigation,
  findNavigationItemByPath,
  type NavigationItem,
} from '@/lib/navigation';
import { useAuth } from '@/lib/contexts/AuthContext';
import {
  LogOut,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';

interface SidebarProps {
  /** Whether the sidebar is collapsed (desktop icon-only mode) */
  collapsed?: boolean;
  /** Callback when collapse state changes */
  onCollapsedChange?: (collapsed: boolean) => void;
  /** Whether the sidebar is open on mobile */
  mobileOpen?: boolean;
  /** Callback when mobile open state changes */
  onMobileOpenChange?: (open: boolean) => void;
}

/**
 * Sidebar component providing navigation for the dashboard.
 * Responsive design: overlay on mobile, collapsible on desktop.
 */
export function Sidebar({
  collapsed = false,
  onCollapsedChange,
  mobileOpen = false,
  onMobileOpenChange,
}: SidebarProps) {
  const pathname = usePathname();
  const { logout } = useAuth();
  const currentNavItem = findNavigationItemByPath(pathname);

  /**
   * Handles navigation item click on mobile to close the sidebar.
   */
  const handleNavClick = () => {
    if (mobileOpen && onMobileOpenChange) {
      onMobileOpenChange(false);
    }
  };

  /**
   * Toggles the collapsed state on desktop.
   */
  const toggleCollapsed = () => {
    if (onCollapsedChange) {
      onCollapsedChange(!collapsed);
    }
  };

  /**
   * Handles logout action.
   */
  const handleLogout = async () => {
    await logout();
  };

  return (
    <>
      {/* Mobile overlay backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => onMobileOpenChange?.(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          // Base styles
          'fixed inset-y-0 left-0 z-50 flex flex-col bg-slate-900 text-white transition-all duration-300 ease-in-out',
          // Desktop styles
          'lg:relative lg:z-auto',
          collapsed ? 'lg:w-16' : 'lg:w-64',
          // Mobile styles
          'w-64 -translate-x-full lg:translate-x-0',
          mobileOpen && 'translate-x-0'
        )}
        aria-label="Sidebar navigation"
      >
        {/* Logo / Branding */}
        <div className="flex h-16 items-center justify-between border-b border-slate-700 px-4">
          {!collapsed && (
            <Link href="/dashboard" className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600">
                <span className="text-lg font-bold">S</span>
              </div>
              <span className="text-xl font-semibold">SmartBiz</span>
            </Link>
          )}
          {collapsed && (
            <Link href="/dashboard" className="mx-auto">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600">
                <span className="text-lg font-bold">S</span>
              </div>
            </Link>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto py-4">
          {mainNavigation.map((group, groupIndex) => (
            <div key={group.title || groupIndex} className="px-3 mb-4">
              {/* Group title (hidden when collapsed) */}
              {!collapsed && group.title && (
                <h2 className="mb-2 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  {group.title}
                </h2>
              )}
              {/* Navigation items */}
              <ul className="space-y-1" role="list">
                {group.items.map((item) => (
                  <li key={item.id}>
                    <NavItem
                      item={item}
                      isActive={currentNavItem?.id === item.id}
                      collapsed={collapsed}
                      onClick={handleNavClick}
                    />
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>

        {/* Bottom section with collapse toggle and logout */}
        <div className="border-t border-slate-700 p-3">
          {/* Desktop collapse toggle */}
          <div className="hidden lg:block mb-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={toggleCollapsed}
              className={cn(
                'w-full text-slate-300 hover:bg-slate-800 hover:text-white',
                collapsed && 'justify-center px-0'
              )}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {collapsed ? (
                <ChevronRight className="h-4 w-4" />
              ) : (
                <>
                  <ChevronLeft className="h-4 w-4 mr-2" />
                  <span>Collapse</span>
                </>
              )}
            </Button>
          </div>

          {/* Logout button */}
          <Button
            variant="ghost"
            size="sm"
            onClick={handleLogout}
            className={cn(
              'w-full text-slate-300 hover:bg-red-600/10 hover:text-red-400',
              collapsed && 'justify-center px-0 lg:justify-center'
            )}
            aria-label="Logout"
          >
            <LogOut className="h-4 w-4" />
            {!collapsed && <span className="ml-2">Logout</span>}
          </Button>
        </div>
      </aside>
    </>
  );
}

/**
 * Individual navigation item component.
 */
interface NavItemProps {
  item: NavigationItem;
  isActive: boolean;
  collapsed: boolean;
  onClick?: () => void;
}

function NavItem({ item, isActive, collapsed, onClick }: NavItemProps) {
  const Icon = item.icon;

  return (
    <Link
      href={item.disabled ? '#' : item.href}
      onClick={item.disabled ? undefined : onClick}
      className={cn(
        // Base styles
        'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
        // Active state
        isActive
          ? 'bg-indigo-600 text-white'
          : 'text-slate-300 hover:bg-slate-800 hover:text-white',
        // Disabled state
        item.disabled && 'cursor-not-allowed opacity-50',
        // Collapsed state
        collapsed && 'justify-center px-2',
        // Badge adjustment
        item.badge !== undefined && !collapsed && 'pr-2'
      )}
      aria-current={isActive ? 'page' : undefined}
      aria-disabled={item.disabled}
      tabIndex={item.disabled ? -1 : undefined}
    >
      <Icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
      {!collapsed && (
        <>
          <span className="flex-1 truncate">{item.label}</span>
          {item.badge !== undefined && item.badge > 0 && (
            <span className="ml-auto flex h-5 min-w-5 items-center justify-center rounded-full bg-red-500 px-1.5 text-xs font-medium text-white">
              {item.badge > 99 ? '99+' : item.badge}
            </span>
          )}
        </>
      )}
      {collapsed && item.badge !== undefined && item.badge > 0 && (
        <span className="absolute right-1 top-1 flex h-2 w-2 rounded-full bg-red-500" />
      )}
    </Link>
  );
}

export default Sidebar;
