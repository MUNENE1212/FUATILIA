/**
 * Checkbox Component
 *
 * A styled checkbox component following the shadcn/ui pattern.
 * Provides consistent checkbox styling with proper accessibility.
 *
 * WHY: Custom checkbox styling ensures visual consistency
 * while maintaining full accessibility support.
 */

import * as React from 'react';
import { cn } from '@/lib/utils';
import { Check } from 'lucide-react';

export interface CheckboxProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type' | 'checked' | 'onChange'> {
  label?: string;
  checked?: boolean;
  onCheckedChange?: (checked: boolean) => void;
}

const Checkbox = React.forwardRef<HTMLInputElement, CheckboxProps>(
  ({ className, label, id, checked, onCheckedChange, ...props }, ref) => {
    const inputId = id || React.useId();

    const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
      onCheckedChange?.(event.target.checked);
    };

    return (
      <div className="flex items-start">
        <div className="flex items-center h-5">
          <div className="relative">
            <input
              type="checkbox"
              ref={ref}
              id={inputId}
              checked={checked}
              onChange={handleChange}
              className={cn(
                'peer h-4 w-4 shrink-0 rounded-sm border border-gray-300',
                'appearance-none bg-white',
                'focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-0',
                'checked:bg-indigo-600 checked:border-indigo-600',
                'disabled:cursor-not-allowed disabled:opacity-50',
                className
              )}
              {...props}
            />
            <Check className="absolute top-0 left-0 h-4 w-4 text-white pointer-events-none opacity-0 peer-checked:opacity-100" />
          </div>
        </div>
        {label && (
          <label
            htmlFor={inputId}
            className="ml-2 text-sm text-gray-600 cursor-pointer select-none"
          >
            {label}
          </label>
        )}
      </div>
    );
  }
);
Checkbox.displayName = 'Checkbox';

export { Checkbox };
