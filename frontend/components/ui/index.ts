/**
 * UI Components Index
 *
 * Centralized exports for all UI components.
 * This allows importing multiple components from a single location.
 *
 * WHY: Simplifies imports throughout the application and provides
 * a clear overview of available UI components.
 */

export { Button, buttonVariants, type ButtonProps } from './button';
export { Input, type InputProps } from './input';
export { Label, type LabelProps } from './label';
export { Card, CardHeader, CardFooter, CardTitle, CardDescription, CardContent } from './card';
export { Alert, AlertTitle, AlertDescription, type AlertProps } from './alert';
export { Checkbox, type CheckboxProps } from './checkbox';
export {
  Select,
  SelectGroup,
  SelectValue,
  SelectTrigger,
  SelectContent,
  SelectLabel,
  SelectItem,
  SelectSeparator,
  SelectSimple,
  type SelectOption,
  type SelectSimpleProps,
} from './select';
export { Badge, badgeVariants, type BadgeProps } from './badge';
export { Textarea, type TextareaProps } from './textarea';
export { Dialog, DialogFooter } from './dialog';
export {
  Table,
  TableHeader,
  TableBody,
  TableFooter,
  TableHead,
  TableRow,
  TableCell,
  TableCaption,
  TableEmpty,
  TableLoading,
} from './table';
