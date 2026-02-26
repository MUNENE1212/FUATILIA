/**
 * Settings Layout
 *
 * Layout for settings pages with sidebar navigation for different
 * settings categories: Profile, Business, Users, Notifications, Security.
 *
 * WHY: A consistent layout with sidebar navigation improves user experience
 * and makes it easy to navigate between different settings categories.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';
import {
  User,
  Building2,
  Users,
  Bell,
  Shield,
  type LucideIcon,
} from 'lucide-react';

/**
 * Settings navigation item
 */
interface SettingsNavItem {
  id: string;
  label: string;
  href: string;
  icon: LucideIcon;
  description: string;
}

/**
 * Settings navigation items configuration
 */
const settingsNavItems: SettingsNavItem[] = [
  {
    id: 'profile',
    label: 'Profile',
    href: '/settings/profile',
    icon: User,
    description: 'Your personal information',
  },
  {
    id: 'business',
    label: 'Business',
    href: '/settings/business',
    icon: Building2,
    description: 'Business details and branding',
  },
  {
    id: 'users',
    label: 'Users',
    href: '/settings/users',
    icon: Users,
    description: 'Manage team members',
  },
  {
    id: 'notifications',
    label: 'Notifications',
    href: '/settings/notifications',
    icon: Bell,
    description: 'Email and alert preferences',
  },
  {
    id: 'security',
    label: 'Security',
    href: '/settings/security',
    icon: Shield,
    description: 'Password and authentication',
  },
];

interface SettingsLayoutProps {
  children: React.ReactNode;
}

/**
 * Settings layout component with sidebar navigation.
 */
export default function SettingsLayout({ children }: SettingsLayoutProps) {
  const pathname = usePathname();

  return (
    <div className="flex flex-col lg:flex-row gap-6">
      {/* Settings Sidebar */}
      <aside className="w-full lg:w-64 flex-shrink-0">
        <nav className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <div className="p-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">Settings</h2>
            <p className="text-sm text-gray-500 mt-1">
              Manage your account settings
            </p>
          </div>
          <ul className="p-2">
            {settingsNavItems.map((item) => {
              const isActive = pathname === item.href || pathname.startsWith(item.href + '/');
              const Icon = item.icon;

              return (
                <li key={item.id}>
                  <Link
                    href={item.href}
                    className={cn(
                      'flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors',
                      isActive
                        ? 'bg-indigo-50 text-indigo-700'
                        : 'text-gray-700 hover:bg-gray-100'
                    )}
                  >
                    <Icon className={cn(
                      'h-5 w-5 flex-shrink-0',
                      isActive ? 'text-indigo-600' : 'text-gray-400'
                    )} />
                    <div className="min-w-0">
                      <span className="block truncate">{item.label}</span>
                      <span className={cn(
                        'block text-xs truncate',
                        isActive ? 'text-indigo-500' : 'text-gray-400'
                      )}>
                        {item.description}
                      </span>
                    </div>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </aside>

      {/* Settings Content */}
      <main className="flex-1 min-w-0">
        {children}
      </main>
    </div>
  );
}
