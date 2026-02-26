/**
 * Categories Management Page
 *
 * Displays and manages product categories with CRUD operations.
 * Provides a clean interface for organizing inventory.
 *
 * WHY: Proper category management is essential for organizing
 * products and enabling efficient filtering and reporting.
 */

'use client';

import * as React from 'react';
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { inventoryAPI } from '@/lib/api-client';
import type { Category, CategoryFormData } from '@/lib/types/inventory';
import { DEFAULT_CATEGORY_FORM } from '@/lib/types/inventory';
import { PageWrapper, EmptyState } from '@/components/dashboard/page-wrapper';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogFooter,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  Plus,
  Edit,
  Trash2,
  Folder,
  AlertCircle,
  Palette,
} from 'lucide-react';
import { cn } from '@/lib/utils';

/**
 * Category form validation schema
 */
const categoryFormSchema = z.object({
  name: z.string().min(1, 'Category name is required').max(100),
  description: z.string().max(500).optional().or(z.literal('')),
  color: z.string().regex(/^#[0-9A-Fa-f]{6}$/, 'Invalid color format').optional().or(z.literal('')),
});

type CategoryFormValues = z.infer<typeof categoryFormSchema>;

/**
 * Preset colors for categories
 */
const PRESET_COLORS = [
  '#6366f1', // Indigo
  '#8b5cf6', // Violet
  '#ec4899', // Pink
  '#ef4444', // Red
  '#f97316', // Orange
  '#eab308', // Yellow
  '#22c55e', // Green
  '#14b8a6', // Teal
  '#0ea5e9', // Sky
  '#64748b', // Slate
];

export default function CategoriesPage() {
  const queryClient = useQueryClient();

  // State
  const [showForm, setShowForm] = React.useState(false);
  const [editingCategory, setEditingCategory] = React.useState<Category | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = React.useState(false);
  const [deletingCategory, setDeletingCategory] = React.useState<Category | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  // Fetch categories
  const { data, isLoading, error: fetchError } = useQuery({
    queryKey: ['categories'],
    queryFn: () => inventoryAPI.getCategories(),
  });

  const categories = data?.data || [];

  // Form setup
  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors },
  } = useForm<CategoryFormValues>({
    resolver: zodResolver(categoryFormSchema),
    defaultValues: DEFAULT_CATEGORY_FORM,
  });

  // Reset form when editing category changes
  React.useEffect(() => {
    if (showForm) {
      if (editingCategory) {
        reset({
          name: editingCategory.name,
          description: editingCategory.description || '',
          color: editingCategory.color || '#6366f1',
        });
      } else {
        reset(DEFAULT_CATEGORY_FORM);
      }
      setError(null);
    }
  }, [editingCategory, showForm, reset]);

  // Create mutation
  const createMutation = useMutation({
    mutationFn: (data: CategoryFormData) => inventoryAPI.createCategory(data as unknown as Record<string, unknown>),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['categories'] });
      setShowForm(false);
      setEditingCategory(null);
      reset();
    },
    onError: (err) => {
      const message = err instanceof Error ? err.message : 'Failed to create category';
      setError(message);
    },
  });

  // Update mutation
  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: CategoryFormData }) =>
      inventoryAPI.updateCategory(id, data as unknown as Record<string, unknown>),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['categories'] });
      setShowForm(false);
      setEditingCategory(null);
      reset();
    },
    onError: (err) => {
      const message = err instanceof Error ? err.message : 'Failed to update category';
      setError(message);
    },
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: number) => inventoryAPI.deleteCategory(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['categories'] });
      setShowDeleteConfirm(false);
      setDeletingCategory(null);
    },
  });

  // Handle form submission
  const onSubmit = async (formData: CategoryFormValues) => {
    const data: CategoryFormData = {
      name: formData.name,
      description: formData.description || undefined,
      color: formData.color || '#6366f1',
    };

    if (editingCategory) {
      updateMutation.mutate({ id: editingCategory.id, data });
    } else {
      createMutation.mutate(data);
    }
  };

  // Handle edit
  const handleEdit = (category: Category) => {
    setEditingCategory(category);
    setShowForm(true);
  };

  // Handle delete
  const handleDelete = (category: Category) => {
    setDeletingCategory(category);
    setShowDeleteConfirm(true);
  };

  // Handle add new
  const handleAddNew = () => {
    setEditingCategory(null);
    setShowForm(true);
  };

  // Handle close form
  const handleCloseForm = () => {
    setShowForm(false);
    setEditingCategory(null);
    reset();
  };

  const isPending = createMutation.isPending || updateMutation.isPending;

  return (
    <PageWrapper
      title="Categories"
      description="Manage product categories for inventory organization"
      actions={
        <Button onClick={handleAddNew}>
          <Plus className="h-4 w-4 mr-2" />
          Add Category
        </Button>
      }
    >
      {/* Loading state */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      )}

      {/* Error state */}
      {fetchError && (
        <Alert variant="error" className="mb-6">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Failed to load categories. Please try again.
          </AlertDescription>
        </Alert>
      )}

      {/* Categories Grid */}
      {!isLoading && !fetchError && categories.length === 0 ? (
        <EmptyState
          icon={Folder}
          title="No categories yet"
          description="Create your first category to organize your products"
          action={
            <Button onClick={handleAddNew}>
              <Plus className="h-4 w-4 mr-2" />
              Add First Category
            </Button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {categories.map((category: Category) => (
            <Card key={category.id} className="group hover:shadow-md transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div
                      className="h-10 w-10 rounded-lg flex items-center justify-center"
                      style={{ backgroundColor: category.color || '#6366f1' }}
                    >
                      <Folder className="h-5 w-5 text-white" />
                    </div>
                    <div>
                      <CardTitle className="text-base">{category.name}</CardTitle>
                      {category.description && (
                        <CardDescription className="text-xs mt-1 line-clamp-1">
                          {category.description}
                        </CardDescription>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleEdit(category)}
                      className="h-8 w-8"
                    >
                      <Edit className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleDelete(category)}
                      className="h-8 w-8 text-red-600 hover:text-red-700"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="pt-0">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-500">Products</span>
                  <Badge variant="secondary">
                    {/* This would come from API in real implementation */}
                    0 items
                  </Badge>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Category Form Modal */}
      <Dialog
        isOpen={showForm}
        onClose={handleCloseForm}
        title={editingCategory ? 'Edit Category' : 'Add Category'}
        description={
          editingCategory
            ? 'Update category information'
            : 'Create a new category for organizing products'
        }
        size="md"
      >
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* Error alert */}
          {error && (
            <Alert variant="error">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {/* Category Name */}
          <div>
            <Label htmlFor="name">Category Name *</Label>
            <Input
              id="name"
              placeholder="e.g., Electronics, Groceries, Clothing"
              {...register('name')}
              error={!!errors.name}
            />
            {errors.name && (
              <p className="text-sm text-red-500 mt-1">{errors.name.message}</p>
            )}
          </div>

          {/* Description */}
          <div>
            <Label htmlFor="description">Description</Label>
            <Textarea
              id="description"
              placeholder="Optional description for this category..."
              rows={3}
              {...register('description')}
            />
            {errors.description && (
              <p className="text-sm text-red-500 mt-1">{errors.description.message}</p>
            )}
          </div>

          {/* Color Picker */}
          <div>
            <Label className="flex items-center gap-2">
              <Palette className="h-4 w-4" />
              Category Color
            </Label>
            <div className="mt-2 space-y-3">
              {/* Preset colors */}
              <div className="flex flex-wrap gap-2">
                {PRESET_COLORS.map((color) => (
                  <button
                    key={color}
                    type="button"
                    onClick={() => setValue('color', color)}
                    className={cn(
                      'h-8 w-8 rounded-lg border-2 transition-all',
                      watch('color') === color
                        ? 'border-gray-900 scale-110'
                        : 'border-transparent hover:scale-105'
                    )}
                    style={{ backgroundColor: color }}
                  />
                ))}
              </div>
              {/* Custom color input */}
              <div className="flex items-center gap-2">
                <div
                  className="h-8 w-8 rounded-lg border border-gray-300"
                  style={{ backgroundColor: watch('color') || '#6366f1' }}
                />
                <Input
                  type="text"
                  placeholder="#6366f1"
                  {...register('color')}
                  className="w-32"
                  error={!!errors.color}
                />
                <input
                  type="color"
                  value={watch('color') || '#6366f1'}
                  onChange={(e) => setValue('color', e.target.value)}
                  className="h-8 w-8 cursor-pointer rounded border border-gray-300"
                />
              </div>
              {errors.color && (
                <p className="text-sm text-red-500">{errors.color.message}</p>
              )}
            </div>
          </div>

          {/* Preview */}
          <div className="bg-gray-50 rounded-lg p-4">
            <p className="text-sm text-gray-500 mb-2">Preview</p>
            <div className="flex items-center gap-3">
              <div
                className="h-10 w-10 rounded-lg flex items-center justify-center"
                style={{ backgroundColor: watch('color') || '#6366f1' }}
              >
                <Folder className="h-5 w-5 text-white" />
              </div>
              <div>
                <p className="font-medium text-gray-900">
                  {watch('name') || 'Category Name'}
                </p>
                <p className="text-sm text-gray-500">
                  {watch('description') || 'Category description'}
                </p>
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={handleCloseForm}>
              Cancel
            </Button>
            <Button type="submit" isLoading={isPending}>
              {editingCategory ? 'Update Category' : 'Create Category'}
            </Button>
          </DialogFooter>
        </form>
      </Dialog>

      {/* Delete Confirmation Modal */}
      <Dialog
        isOpen={showDeleteConfirm}
        onClose={() => {
          setShowDeleteConfirm(false);
          setDeletingCategory(null);
        }}
        title="Delete Category"
        size="sm"
      >
        <div className="space-y-4">
          <Alert variant="warning">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Products in this category will become uncategorized.
            </AlertDescription>
          </Alert>
          <p>
            Are you sure you want to delete{' '}
            <strong>{deletingCategory?.name}</strong>?
          </p>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowDeleteConfirm(false);
                setDeletingCategory(null);
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              isLoading={deleteMutation.isPending}
              onClick={() => {
                if (deletingCategory) {
                  deleteMutation.mutate(deletingCategory.id);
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
