/**
 * Settings Page
 *
 * Main settings page that displays an overview of all settings categories
 * and quick links to each settings section.
 *
 * WHY: A settings overview page provides a central hub for accessing
 * all configuration options and helps users understand available settings.
 */

'use client';

import * as React from 'react';
import Link from 'next/link';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import {
  User,
  Building2,
  Users,
  Bell,
  Shield,
  ChevronRight,
} from 'lucide-react';

/**
 * Settings category for the overview cards
 */
interface SettingsCategory {
  id: string;
  title: string;
  description: string;
  icon: React.ComponentType<{ className?: string }>;
  href: string;
  items: string[];
}

/**
 * Settings categories configuration
 */
const settingsCategories: SettingsCategory[] = [
  {
    id: 'profile',
    title: 'Profile Settings',
    description: 'Manage your personal information and preferences',
    icon: User,
    href: '/settings/profile',
    items: ['Update name and email', 'Change password', 'Upload avatar'],
  },
  {
    id: 'business',
    title: 'Business Settings',
    description: 'Configure your business details and branding',
    icon: Building2,
    href: '/settings/business',
    items: ['Business name and logo', 'Currency settings', 'Tax configuration', 'Receipt customization'],
  },
  {
    id: 'users',
    title: 'User Management',
    description: 'Manage team members and their access',
    icon: Users,
    href: '/settings/users',
    items: ['Add and edit users', 'Assign roles', 'Activate or deactivate', 'Reset passwords'],
  },
  {
    id: 'notifications',
    title: 'Notification Settings',
    description: 'Configure how you receive alerts and updates',
    icon: Bell,
    href: '/settings/notifications',
    items: ['Email notifications', 'Low stock alerts', 'Daily summaries', 'Payment notifications'],
  },
  {
    id: 'security',
    title: 'Security Settings',
    description: 'Protect your account with security features',
    icon: Shield,
    href: '/settings/security',
    items: ['Two-factor authentication', 'Session management', 'Login history', 'API keys'],
  },
];

export default function SettingsPage() {
  return (
    <PageWrapper
      title="Settings"
      description="Manage your account and application settings"
      breadcrumbs={[{ label: 'Settings' }]}
    >
      <div className="space-y-6">
        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-lg bg-indigo-100 flex items-center justify-center">
                  <Users className="h-6 w-6 text-indigo-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Team Members</p>
                  <p className="text-2xl font-semibold text-gray-900">-</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-lg bg-green-100 flex items-center justify-center">
                  <Shield className="h-6 w-6 text-green-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Security Status</p>
                  <p className="text-2xl font-semibold text-gray-900">Active</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-lg bg-amber-100 flex items-center justify-center">
                  <Bell className="h-6 w-6 text-amber-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Notifications</p>
                  <p className="text-2xl font-semibold text-gray-900">Enabled</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Settings Categories */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {settingsCategories.map((category) => {
            const Icon = category.icon;
            return (
              <Link key={category.id} href={category.href}>
                <Card className="h-full hover:border-indigo-300 hover:shadow-md transition-all cursor-pointer group">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div className="h-10 w-10 rounded-lg bg-gray-100 flex items-center justify-center group-hover:bg-indigo-100 transition-colors">
                        <Icon className="h-5 w-5 text-gray-600 group-hover:text-indigo-600 transition-colors" />
                      </div>
                      <ChevronRight className="h-5 w-5 text-gray-400 group-hover:text-indigo-600 transition-colors" />
                    </div>
                    <CardTitle className="text-lg mt-4">{category.title}</CardTitle>
                    <CardDescription>{category.description}</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <ul className="space-y-2">
                      {category.items.map((item, index) => (
                        <li key={index} className="flex items-center gap-2 text-sm text-gray-600">
                          <div className="h-1.5 w-1.5 rounded-full bg-gray-300" />
                          {item}
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      </div>
    </PageWrapper>
  );
}
