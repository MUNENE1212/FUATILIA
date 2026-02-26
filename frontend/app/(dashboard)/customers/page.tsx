/**
 * Customers List Page
 *
 * Displays a data table with all customers including search,
 * filtering, sorting, and quick actions.
 *
 * WHY: A comprehensive customer list is essential for managing
 * customer relationships and tracking credit accounts.
 */

'use client';

import * as React from 'react';
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { useSearchParams, useRouter } from 'next/navigation';
import { customersAPI } from '@/lib/api-client';
import type {
  Customer,
  CustomerFilters,
  CustomerStatus,
  CreditStatus,
} from '@/lib/types/customers';
import {
  getCreditStatus,
  getCreditStatusLabel,
  getCreditStatusVariant,
  getCustomerStatusLabel,
  getCustomerStatusVariant,
  formatPhoneNumber,
} from '@/lib/types/customers';
import { formatCurrency } from '@/lib/types/sales';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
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
import {
  Plus,
  Search,
  Eye,
  Edit,
  Trash2,
  User,
  ChevronLeft,
  ChevronRight,
  X,
  CreditCard,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { CustomerForm } from '@/components/customers/customer-form';
import { Dialog, DialogFooter } from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { AlertCircle } from 'lucide-react';

/**
 * Status filter options
 */
const STATUS_OPTIONS = [
  { value: '', label: 'All Status' },
  { value: 'active', label: 'Active' },
  { value: 'inactive', label: 'Inactive' },
];

/**
 * Credit status filter options
 */
const CREDIT_STATUS_OPTIONS = [
  { value: '', label: 'All Credit Status' },
  { value: 'good_standing', label: 'Good Standing' },
  { value: 'near_limit', label: 'Near Limit' },
  { value: 'over_limit', label: 'Over Limit' },
  { value: 'no_credit', label: 'No Credit' },
];

export default function CustomersListPage() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const queryClient = useQueryClient();

  // State for filters
  const [search, setSearch] = React.useState(searchParams.get('search') || '');
  const [statusFilter, setStatusFilter] = React.useState<string>(
    searchParams.get('status') || ''
  );
  const [creditStatusFilter, setCreditStatusFilter] = React.useState<string>(
    searchParams.get('credit_status') || ''
  );
  const [sortBy, setSortBy] = React.useState('name');
  const [sortOrder, setSortOrder] = React.useState<'asc' | 'desc'>('asc');
  const [page, setPage] = React.useState(1);
  const [perPage] = React.useState(15);

  // Modal states
  const [showCustomerForm, setShowCustomerForm] = React.useState(false);
  const [editingCustomer, setEditingCustomer] = React.useState<Customer | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = React.useState(false);
  const [deletingCustomer, setDeletingCustomer] = React.useState<Customer | null>(null);

  // Build query params
  const queryParams: CustomerFilters = {
    search: search || undefined,
    status: statusFilter as CustomerStatus || undefined,
    credit_status: creditStatusFilter as CreditStatus || undefined,
    sort_by: sortBy as CustomerFilters['sort_by'],
    sort_order: sortOrder,
    page,
    per_page: perPage,
  };

  // Fetch customers
  const {
    data: customersData,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['customers', queryParams],
    queryFn: () => customersAPI.getCustomers(queryParams as Record<string, unknown>),
  });

  const customers = customersData?.data || [];
  const totalCustomers = customersData?.total || 0;
  const totalPages = customersData?.total_pages || 1;

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: number) => customersAPI.deleteCustomer(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['customers'] });
      setShowDeleteConfirm(false);
      setDeletingCustomer(null);
    },
  });

  // Handle search change
  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearch(e.target.value);
    setPage(1);
  };

  // Handle filter change
  const handleFilterChange = (filterType: string, value: string) => {
    switch (filterType) {
      case 'status':
        setStatusFilter(value);
        break;
      case 'credit_status':
        setCreditStatusFilter(value);
        break;
    }
    setPage(1);
  };

  // Handle sort
  const handleSort = (field: string) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(field);
      setSortOrder('asc');
    }
  };

  // Handle edit
  const handleEdit = (customer: Customer) => {
    setEditingCustomer(customer);
    setShowCustomerForm(true);
  };

  // Handle delete
  const handleDelete = (customer: Customer) => {
    setDeletingCustomer(customer);
    setShowDeleteConfirm(true);
  };

  // Handle view
  const handleView = (customerId: number) => {
    router.push(`/customers/${customerId}`);
  };

  // Clear all filters
  const clearFilters = () => {
    setSearch('');
    setStatusFilter('');
    setCreditStatusFilter('');
    setPage(1);
  };

  const hasActiveFilters = search || statusFilter || creditStatusFilter;

  return (
    <PageWrapper
      title="Customers"
      description={`${totalCustomers} customers`}
      actions={
        <Button onClick={() => {
          setEditingCustomer(null);
          setShowCustomerForm(true);
        }}>
          <Plus className="h-4 w-4 mr-2" />
          Add Customer
        </Button>
      }
    >
      {/* Filters Bar */}
      <div className="bg-white rounded-lg border border-gray-200 p-4 mb-6">
        <div className="flex flex-col lg:flex-row gap-4">
          {/* Search */}
          <div className="flex-1">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Search by name, phone, or email..."
                value={search}
                onChange={handleSearchChange}
                className="pl-10"
              />
            </div>
          </div>

          {/* Status Filter */}
          <div className="w-full lg:w-40">
            <Select
              value={statusFilter}
              onValueChange={(value) => handleFilterChange('status', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                {STATUS_OPTIONS.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Credit Status Filter */}
          <div className="w-full lg:w-48">
            <Select
              value={creditStatusFilter}
              onValueChange={(value) => handleFilterChange('credit_status', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Credit Status" />
              </SelectTrigger>
              <SelectContent>
                {CREDIT_STATUS_OPTIONS.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Clear Filters */}
          {hasActiveFilters && (
            <Button variant="ghost" onClick={clearFilters}>
              <X className="h-4 w-4 mr-1" />
              Clear
            </Button>
          )}
        </div>

        {/* Active Filters Display */}
        {hasActiveFilters && (
          <div className="flex flex-wrap gap-2 mt-3 pt-3 border-t border-gray-200">
            <span className="text-sm text-gray-500">Active filters:</span>
            {search && (
              <Badge variant="secondary">
                Search: {search}
              </Badge>
            )}
            {statusFilter && (
              <Badge variant="secondary">
                Status: {getCustomerStatusLabel(statusFilter as CustomerStatus)}
              </Badge>
            )}
            {creditStatusFilter && (
              <Badge variant="secondary">
                Credit: {getCreditStatusLabel(creditStatusFilter as CreditStatus)}
              </Badge>
            )}
          </div>
        )}
      </div>

      {/* Customers Table */}
      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-12">Avatar</TableHead>
              <TableHead
                sortable
                sortDirection={sortBy === 'name' ? sortOrder : null}
                onSort={() => handleSort('name')}
              >
                Name
              </TableHead>
              <TableHead>Phone</TableHead>
              <TableHead>Email</TableHead>
              <TableHead
                sortable
                sortDirection={sortBy === 'credit_balance' ? sortOrder : null}
                onSort={() => handleSort('credit_balance')}
              >
                Credit Balance
              </TableHead>
              <TableHead
                sortable
                sortDirection={sortBy === 'total_purchases' ? sortOrder : null}
                onSort={() => handleSort('total_purchases')}
              >
                Total Purchases
              </TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="w-28">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableLoading colSpan={8} />
            ) : error ? (
              <TableRow>
                <TableCell colSpan={8} className="text-center py-8 text-red-500">
                  Failed to load customers. Please try again.
                </TableCell>
              </TableRow>
            ) : customers.length === 0 ? (
              <TableEmpty
                message="No customers found"
                description={hasActiveFilters ? 'Try adjusting your filters' : 'Add your first customer to get started'}
                colSpan={8}
              />
            ) : (
              customers.map((customer: Customer) => {
                const creditStatus = getCreditStatus(customer.credit_balance, customer.credit_limit);
                return (
                  <TableRow
                    key={customer.id}
                    className="cursor-pointer hover:bg-gray-50"
                    onClick={() => handleView(customer.id)}
                  >
                    <TableCell>
                      <div className="h-10 w-10 rounded-full bg-indigo-100 flex items-center justify-center">
                        <User className="h-5 w-5 text-indigo-600" />
                      </div>
                    </TableCell>
                    <TableCell>
                      <div>
                        <p className="font-medium text-gray-900">{customer.name}</p>
                        <Badge
                          variant={customer.type === 'wholesale' ? 'default' : 'secondary'}
                          className="text-xs mt-1"
                        >
                          {customer.type}
                        </Badge>
                      </div>
                    </TableCell>
                    <TableCell>
                      {customer.phone ? (
                        <span className="text-gray-600">{formatPhoneNumber(customer.phone)}</span>
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </TableCell>
                    <TableCell>
                      {customer.email ? (
                        <span className="text-gray-600">{customer.email}</span>
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <span className={cn(
                          'font-medium',
                          customer.credit_balance > 0 ? 'text-red-600' : 'text-gray-900'
                        )}>
                          {formatCurrency(customer.credit_balance)}
                        </span>
                        {customer.credit_limit > 0 && (
                          <Badge variant={getCreditStatusVariant(creditStatus)} className="text-xs">
                            <CreditCard className="h-3 w-3 mr-1" />
                            {getCreditStatusLabel(creditStatus)}
                          </Badge>
                        )}
                      </div>
                      {customer.credit_limit > 0 && (
                        <p className="text-xs text-gray-500 mt-0.5">
                          Limit: {formatCurrency(customer.credit_limit)}
                        </p>
                      )}
                    </TableCell>
                    <TableCell>
                      <span className="font-medium text-gray-900">
                        {formatCurrency(customer.total_purchases)}
                      </span>
                      <p className="text-xs text-gray-500 mt-0.5">
                        {customer.total_transactions} transactions
                      </p>
                    </TableCell>
                    <TableCell>
                      <Badge variant={getCustomerStatusVariant(customer.status)}>
                        {getCustomerStatusLabel(customer.status)}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleView(customer.id)}
                          title="View customer"
                        >
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleEdit(customer)}
                          title="Edit customer"
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleDelete(customer)}
                          title="Delete customer"
                          className="text-red-600 hover:text-red-700"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-gray-500">
            Showing {((page - 1) * perPage) + 1} to {Math.min(page * perPage, totalCustomers)} of {totalCustomers} customers
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page - 1)}
              disabled={page === 1}
            >
              <ChevronLeft className="h-4 w-4" />
              Previous
            </Button>
            <div className="flex items-center gap-1">
              {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                let pageNum: number;
                if (totalPages <= 5) {
                  pageNum = i + 1;
                } else if (page <= 3) {
                  pageNum = i + 1;
                } else if (page >= totalPages - 2) {
                  pageNum = totalPages - 4 + i;
                } else {
                  pageNum = page - 2 + i;
                }
                return (
                  <Button
                    key={pageNum}
                    variant={page === pageNum ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setPage(pageNum)}
                    className="w-8"
                  >
                    {pageNum}
                  </Button>
                );
              })}
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page + 1)}
              disabled={page === totalPages}
            >
              Next
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}

      {/* Customer Form Modal */}
      <CustomerForm
        customer={editingCustomer}
        isOpen={showCustomerForm}
        onClose={() => {
          setShowCustomerForm(false);
          setEditingCustomer(null);
        }}
        onSuccess={() => {
          setShowCustomerForm(false);
          setEditingCustomer(null);
        }}
      />

      {/* Delete Confirmation Modal */}
      <Dialog
        isOpen={showDeleteConfirm}
        onClose={() => {
          setShowDeleteConfirm(false);
          setDeletingCustomer(null);
        }}
        title="Delete Customer"
        size="sm"
      >
        <div className="space-y-4">
          <Alert variant="warning">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              This action cannot be undone.
            </AlertDescription>
          </Alert>
          <p>
            Are you sure you want to delete <strong>{deletingCustomer?.name}</strong>?
            This will remove the customer and all associated data.
          </p>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowDeleteConfirm(false);
                setDeletingCustomer(null);
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              isLoading={deleteMutation.isPending}
              onClick={() => {
                if (deletingCustomer) {
                  deleteMutation.mutate(deletingCustomer.id);
                }
              }}
            >
              Delete
            </Button>
          </DialogFooter>
        </div>
      </Dialog>
    </PageWrapper>
  );
}
