/**
 * Header Component
 *
 * A responsive header component for the dashboard.
 * Features:
 * - Mobile menu toggle (hamburger)
 * - Global search bar
 * - Notifications dropdown
 * - User menu (profile, settings, logout)
 *
 * WHY: A consistent header provides quick access to common actions
 * and user-specific functionality across all dashboard pages.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useAuth } from '@/lib/contexts/AuthContext';
import { userMenuItems } from '@/lib/navigation';
import {
  Menu,
  Search,
  Bell,
  User,
  Settings,
  LogOut,
  ChevronDown,
  X,
} from 'lucide-react';

interface HeaderProps {
  /** Callback when mobile menu toggle is clicked */
  onMenuToggle?: () => void;
  /** Whether the mobile menu is currently open */
  isMobileMenuOpen?: boolean;
}

/**
 * Header component providing search, notifications, and user menu.
 */
export function Header({ onMenuToggle, isMobileMenuOpen }: HeaderProps) {
  const router = useRouter();
  const { user, logout } = useAuth();
  const [searchQuery, setSearchQuery] = React.useState('');
  const [isSearchFocused, setIsSearchFocused] = React.useState(false);
  const [isNotificationsOpen, setIsNotificationsOpen] = React.useState(false);
  const [isUserMenuOpen, setIsUserMenuOpen] = React.useState(false);

  // Refs for click outside detection
  const notificationsRef = React.useRef<HTMLDivElement>(null);
  const userMenuRef = React.useRef<HTMLDivElement>(null);

  // Sample notifications - in production, this would come from an API
  const notifications = [
    {
      id: '1',
      title: 'New sale recorded',
      message: 'Sale #1234 was completed successfully',
      time: '5 min ago',
      read: false,
    },
    {
      id: '2',
      title: 'Low stock alert',
      message: 'Product "Widget A" is running low',
      time: '1 hour ago',
      read: false,
    },
    {
      id: '3',
      title: 'Daily report ready',
      message: 'Your daily sales report is available',
      time: '2 hours ago',
      read: true,
    },
  ];

  const unreadCount = notifications.filter((n) => !n.read).length;

  /**
   * Handle click outside to close dropdowns.
   */
  React.useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (
        notificationsRef.current &&
        !notificationsRef.current.contains(event.target as Node)
      ) {
        setIsNotificationsOpen(false);
      }
      if (
        userMenuRef.current &&
        !userMenuRef.current.contains(event.target as Node)
      ) {
        setIsUserMenuOpen(false);
      }
    }

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  /**
   * Handle keyboard navigation for dropdowns.
   */
  React.useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setIsNotificationsOpen(false);
        setIsUserMenuOpen(false);
      }
    }

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, []);

  /**
   * Handle search form submission.
   */
  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      router.push(`/search?q=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  /**
   * Clear search input.
   */
  const handleClearSearch = () => {
    setSearchQuery('');
  };

  /**
   * Handle logout action.
   */
  const handleLogout = async () => {
    setIsUserMenuOpen(false);
    await logout();
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-gray-200 bg-white px-4 lg:px-6">
      {/* Left section: Mobile menu toggle + Search */}
      <div className="flex items-center gap-4 flex-1">
        {/* Mobile menu toggle */}
        <Button
          variant="ghost"
          size="icon"
          className="lg:hidden"
          onClick={onMenuToggle}
          aria-label={isMobileMenuOpen ? 'Close menu' : 'Open menu'}
          aria-expanded={isMobileMenuOpen}
        >
          {isMobileMenuOpen ? (
            <X className="h-5 w-5" />
          ) : (
            <Menu className="h-5 w-5" />
          )}
        </Button>

        {/* Search bar */}
        <form
          onSubmit={handleSearchSubmit}
          className="hidden sm:block relative flex-1 max-w-md"
        >
          <div className="relative">
            <Search
              className={cn(
                'absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 transition-colors',
                isSearchFocused ? 'text-indigo-600' : 'text-gray-400'
              )}
              aria-hidden="true"
            />
            <Input
              type="search"
              placeholder="Search products, sales, customers..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onFocus={() => setIsSearchFocused(true)}
              onBlur={() => setIsSearchFocused(false)}
              className="pl-10 pr-8"
              aria-label="Global search"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={handleClearSearch}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                aria-label="Clear search"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>
        </form>

        {/* Mobile search button */}
        <Button
          variant="ghost"
          size="icon"
          className="sm:hidden"
          aria-label="Search"
        >
          <Search className="h-5 w-5" />
        </Button>
      </div>

      {/* Right section: Notifications + User menu */}
      <div className="flex items-center gap-2">
        {/* Notifications dropdown */}
        <div className="relative" ref={notificationsRef}>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setIsNotificationsOpen(!isNotificationsOpen)}
            className="relative"
            aria-label={`Notifications${unreadCount > 0 ? ` (${unreadCount} unread)` : ''}`}
            aria-expanded={isNotificationsOpen}
            aria-haspopup="true"
          >
            <Bell className="h-5 w-5" />
            {unreadCount > 0 && (
              <span className="absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-medium text-white">
                {unreadCount > 9 ? '9+' : unreadCount}
              </span>
            )}
          </Button>

          {/* Notifications dropdown panel */}
          {isNotificationsOpen && (
            <div
              className="absolute right-0 mt-2 w-80 origin-top-right rounded-lg bg-white py-2 shadow-lg ring-1 ring-black/5 focus:outline-none"
              role="menu"
              aria-orientation="vertical"
              aria-labelledby="notifications-menu"
            >
              <div className="flex items-center justify-between px-4 py-2 border-b border-gray-100">
                <h3 className="text-sm font-semibold text-gray-900">
                  Notifications
                </h3>
                <button
                  className="text-xs text-indigo-600 hover:text-indigo-800"
                  onClick={() => setIsNotificationsOpen(false)}
                >
                  Mark all read
                </button>
              </div>
              <div className="max-h-80 overflow-y-auto">
                {notifications.length === 0 ? (
                  <p className="px-4 py-8 text-center text-sm text-gray-500">
                    No notifications
                  </p>
                ) : (
                  notifications.map((notification) => (
                    <button
                      key={notification.id}
                      className={cn(
                        'w-full px-4 py-3 text-left hover:bg-gray-50 transition-colors',
                        !notification.read && 'bg-indigo-50/50'
                      )}
                      role="menuitem"
                    >
                      <div className="flex items-start gap-3">
                        <div
                          className={cn(
                            'mt-1 h-2 w-2 rounded-full flex-shrink-0',
                            notification.read ? 'bg-gray-300' : 'bg-indigo-600'
                          )}
                        />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-gray-900 truncate">
                            {notification.title}
                          </p>
                          <p className="text-sm text-gray-500 truncate">
                            {notification.message}
                          </p>
                          <p className="mt-1 text-xs text-gray-400">
                            {notification.time}
                          </p>
                        </div>
                      </div>
                    </button>
                  ))
                )}
              </div>
              <div className="border-t border-gray-100 px-4 py-2">
                <Link
                  href="/notifications"
                  className="block text-center text-sm text-indigo-600 hover:text-indigo-800"
                  onClick={() => setIsNotificationsOpen(false)}
                >
                  View all notifications
                </Link>
              </div>
            </div>
          )}
        </div>

        {/* User menu dropdown */}
        <div className="relative" ref={userMenuRef}>
          <Button
            variant="ghost"
            onClick={() => setIsUserMenuOpen(!isUserMenuOpen)}
            className="flex items-center gap-2 px-2"
            aria-label="User menu"
            aria-expanded={isUserMenuOpen}
            aria-haspopup="true"
          >
            {/* User avatar */}
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
              {user?.full_name ? (
                <span className="text-sm font-medium">
                  {user.full_name.charAt(0).toUpperCase()}
                </span>
              ) : (
                <User className="h-4 w-4" />
              )}
            </div>
            <div className="hidden md:block text-left">
              <p className="text-sm font-medium text-gray-900 truncate max-w-32">
                {user?.full_name || 'User'}
              </p>
              <p className="text-xs text-gray-500 truncate max-w-32">
                {user?.email || ''}
              </p>
            </div>
            <ChevronDown
              className={cn(
                'hidden h-4 w-4 text-gray-400 transition-transform md:block',
                isUserMenuOpen && 'rotate-180'
              )}
            />
          </Button>

          {/* User dropdown panel */}
          {isUserMenuOpen && (
            <div
              className="absolute right-0 mt-2 w-56 origin-top-right rounded-lg bg-white py-2 shadow-lg ring-1 ring-black/5 focus:outline-none"
              role="menu"
              aria-orientation="vertical"
            >
              {/* User info (mobile only) */}
              <div className="border-b border-gray-100 px-4 py-3 md:hidden">
                <p className="text-sm font-medium text-gray-900">
                  {user?.full_name || 'User'}
                </p>
                <p className="text-xs text-gray-500">{user?.email || ''}</p>
              </div>

              {/* Menu items */}
              {userMenuItems.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.id}
                    href={item.href}
                    className="flex items-center gap-3 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
                    role="menuitem"
                    onClick={() => setIsUserMenuOpen(false)}
                  >
                    <Icon className="h-4 w-4 text-gray-400" />
                    {item.label}
                  </Link>
                );
              })}

              {/* Logout */}
              <button
                onClick={handleLogout}
                className="flex w-full items-center gap-3 px-4 py-2 text-sm text-red-600 hover:bg-red-50"
                role="menuitem"
              >
                <LogOut className="h-4 w-4" />
                Logout
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

export default Header;
