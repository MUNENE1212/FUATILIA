/**
 * User Management Page
 *
 * Allows administrators to manage users including adding, editing,
 * activating/deactivating users, and resetting passwords.
 *
 * WHY: A dedicated user management page provides centralized control
 * over team member access and permissions.
 */

'use client';

import * as React from 'react';
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { settingsAPI } from '@/lib/api-client';
import type { User } from '@/lib/types/settings';
import {
  getUserRoleLabel,
  getUserRoleVariant,
  getUserStatusLabel,
  getUserStatusVariant,
} from '@/lib/types/settings';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableHeader,
  TableBody,
  TableHead,
  TableRow,
  TableCell,
  TableEmpty,
  TableLoading,
} from '@/components/ui/table';
import { Dialog, DialogFooter } from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { UserForm } from '@/components/settings/user-form';
import {
  Plus,
  Search,
  Edit,
  Key,
  UserCheck,
  UserX,
  AlertCircle,
  Trash2,
  MoreVertical,
} from 'lucide-react';

export default function UserManagementPage() {
  const queryClient = useQueryClient();

  // State
  const [search, setSearch] = React.useState('');
  const [showUserForm, setShowUserForm] = React.useState(false);
  const [editingUser, setEditingUser] = React.useState<User | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = React.useState(false);
  const [deactivatingUser, setDeactivatingUser] = React.useState<User | null>(null);
  const [showResetConfirm, setShowResetConfirm] = React.useState(false);
  const [resettingUser, setResettingUser] = React.useState<User | null>(null);

  // Fetch users
  const {
    data: usersData,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['users', { search }],
    queryFn: () => settingsAPI.getUsers({ search: search || undefined }),
  });

  const users = usersData?.data || [];

  // Activate user mutation
  const activateMutation = useMutation({
    mutationFn: (id: number) => settingsAPI.activateUser(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setDeactivatingUser(null);
    },
  });

  // Deactivate user mutation
  const deactivateMutation = useMutation({
    mutationFn: (id: number) => settingsAPI.deactivateUser(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setShowDeleteConfirm(false);
      setDeactivatingUser(null);
    },
  });

  // Reset password mutation
  const resetPasswordMutation = useMutation({
    mutationFn: (id: number) => settingsAPI.resetUserPassword(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setShowResetConfirm(false);
      setResettingUser(null);
    },
  });

  // Handle edit
  const handleEdit = (user: User) => {
    setEditingUser(user);
    setShowUserForm(true);
  };

  // Handle toggle activation
  const handleToggleActivation = (user: User) => {
    setDeactivatingUser(user);
    setShowDeleteConfirm(true);
  };

  // Handle reset password
  const handleResetPassword = (user: User) => {
    setResettingUser(user);
    setShowResetConfirm(true);
  };

  // Confirm toggle activation
  const confirmToggleActivation = () => {
    if (deactivatingUser) {
      if (deactivatingUser.is_active) {
        deactivateMutation.mutate(deactivatingUser.id);
      } else {
        activateMutation.mutate(deactivatingUser.id);
      }
    }
  };

  // Confirm reset password
  const confirmResetPassword = () => {
    if (resettingUser) {
      resetPasswordMutation.mutate(resettingUser.id);
    }
  };

  // Filter users by search
  const filteredUsers = React.useMemo(() => {
    if (!search) return users;
    const searchLower = search.toLowerCase();
    return users.filter(
      (user: User) =>
        user.name.toLowerCase().includes(searchLower) ||
        user.email.toLowerCase().includes(searchLower)
    );
  }, [users, search]);

  // Format last login
  const formatLastLogin = (dateString?: string): string => {
    if (!dateString) return 'Never';
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays === 0) {
      return 'Today';
    } else if (diffDays === 1) {
      return 'Yesterday';
    } else if (diffDays < 7) {
      return `${diffDays} days ago`;
    } else {
      return date.toLocaleDateString();
    }
  };

  return (
    <PageWrapper
      title="User Management"
      description="Manage team members and their access"
      breadcrumbs={[{ label: 'Settings', href: '/settings' }, { label: 'Users' }]}
      actions={
        <Button onClick={() => {
          setEditingUser(null);
          setShowUserForm(true);
        }}>
          <Plus className="h-4 w-4 mr-2" />
          Add User
        </Button>
      }
    >
      {/* Search Bar */}
      <div className="bg-white rounded-lg border border-gray-200 p-4 mb-6">
        <div className="relative max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
          <Input
            placeholder="Search by name or email..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {/* Users Table */}
      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>User</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Last Login</TableHead>
              <TableHead>Created</TableHead>
              <TableHead className="w-40">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableLoading colSpan={6} />
            ) : error ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8 text-red-500">
                  Failed to load users. Please try again.
                </TableCell>
              </TableRow>
            ) : filteredUsers.length === 0 ? (
              <TableEmpty
                message="No users found"
                description={search ? 'Try adjusting your search' : 'Add your first user to get started'}
                colSpan={6}
              />
            ) : (
              filteredUsers.map((user: User) => (
                <TableRow key={user.id}>
                  <TableCell>
                    <div className="flex items-center gap-3">
                      <div className="h-10 w-10 rounded-full bg-indigo-100 flex items-center justify-center">
                        {user.avatar_url ? (
                          <img
                            src={user.avatar_url}
                            alt={user.name}
                            className="h-full w-full rounded-full object-cover"
                          />
                        ) : (
                          <span className="text-sm font-medium text-indigo-600">
                            {user.name.charAt(0).toUpperCase()}
                          </span>
                        )}
                      </div>
                      <div>
                        <p className="font-medium text-gray-900">{user.name}</p>
                        <p className="text-sm text-gray-500">{user.email}</p>
                      </div>
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge variant={getUserRoleVariant(user.role)}>
                      {getUserRoleLabel(user.role)}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant={getUserStatusVariant(user.status)}>
                      {getUserStatusLabel(user.status)}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <span className="text-sm text-gray-600">
                      {formatLastLogin(user.last_login)}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className="text-sm text-gray-600">
                      {new Date(user.created_at).toLocaleDateString()}
                    </span>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1">
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleEdit(user)}
                        title="Edit user"
                      >
                        <Edit className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleResetPassword(user)}
                        title="Reset password"
                      >
                        <Key className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleToggleActivation(user)}
                        title={user.is_active ? 'Deactivate user' : 'Activate user'}
                        className={user.is_active ? 'text-red-600 hover:text-red-700' : 'text-green-600 hover:text-green-700'}
                      >
                        {user.is_active ? (
                          <UserX className="h-4 w-4" />
                        ) : (
                          <UserCheck className="h-4 w-4" />
                        )}
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* User Form Modal */}
      <UserForm
        user={editingUser}
        isOpen={showUserForm}
        onClose={() => {
          setShowUserForm(false);
          setEditingUser(null);
        }}
        onSuccess={() => {
          setShowUserForm(false);
          setEditingUser(null);
        }}
      />

      {/* Toggle Activation Confirmation Modal */}
      <Dialog
        isOpen={showDeleteConfirm}
        onClose={() => {
          setShowDeleteConfirm(false);
          setDeactivatingUser(null);
        }}
        title={deactivatingUser?.is_active ? 'Deactivate User' : 'Activate User'}
        size="sm"
      >
        <div className="space-y-4">
          <Alert variant={deactivatingUser?.is_active ? 'warning' : 'info'}>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              {deactivatingUser?.is_active
                ? 'This user will not be able to access the system.'
                : 'This user will regain access to the system.'}
            </AlertDescription>
          </Alert>
          <p>
            Are you sure you want to {deactivatingUser?.is_active ? 'deactivate' : 'activate'}{' '}
            <strong>{deactivatingUser?.name}</strong>?
          </p>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowDeleteConfirm(false);
                setDeactivatingUser(null);
              }}
            >
              Cancel
            </Button>
            <Button
              variant={deactivatingUser?.is_active ? 'destructive' : 'default'}
              isLoading={deactivateMutation.isPending || activateMutation.isPending}
              onClick={confirmToggleActivation}
            >
              {deactivatingUser?.is_active ? 'Deactivate' : 'Activate'}
            </Button>
          </DialogFooter>
        </div>
      </Dialog>

      {/* Reset Password Confirmation Modal */}
      <Dialog
        isOpen={showResetConfirm}
        onClose={() => {
          setShowResetConfirm(false);
          setResettingUser(null);
        }}
        title="Reset Password"
        size="sm"
      >
        <div className="space-y-4">
          <Alert variant="info">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              A password reset email will be sent to the user.
            </AlertDescription>
          </Alert>
          <p>
            Are you sure you want to reset the password for{' '}
            <strong>{resettingUser?.name}</strong>?
          </p>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowResetConfirm(false);
                setResettingUser(null);
              }}
            >
              Cancel
            </Button>
            <Button
              isLoading={resetPasswordMutation.isPending}
              onClick={confirmResetPassword}
            >
              Reset Password
            </Button>
          </DialogFooter>
        </div>
      </Dialog>
    </PageWrapper>
  );
}
