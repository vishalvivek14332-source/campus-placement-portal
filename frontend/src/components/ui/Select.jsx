import { forwardRef, useId } from "react";

/**
 * Select — labeled select dropdown. Pass either `options` (array of
 * { value, label }) or plain <option> children. forwardRef so
 * react-hook-form's register() ref can attach directly.
 *
 * @param {{
 *   label?: string, helperText?: string, error?: string,
 *   required?: boolean, disabled?: boolean, className?: string,
 *   options?: { value: string|number, label: string }[],
 *   placeholder?: string,
 *   children?: import("react").ReactNode,
 * } & import("react").SelectHTMLAttributes<HTMLSelectElement>} props
 */
const Select = forwardRef(function Select(
  {
    label,
    helperText,
    error,
    required = false,
    disabled = false,
    className = "",
    options,
    placeholder,
    id,
    children,
    ...rest
  },
  ref
) {
  const autoId = useId();
  const selectId = id ?? autoId;

  return (
    <div>
      {label && (
        <label htmlFor={selectId} className="block text-sm font-medium text-gray-700">
          {label}
          {required && <span className="ml-0.5 text-red-500">*</span>}
        </label>
      )}
      <select
        ref={ref}
        id={selectId}
        disabled={disabled}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${selectId}-error` : helperText ? `${selectId}-helper` : undefined}
        className={`mt-1 block w-full rounded-md border px-3 py-2 text-sm shadow-sm
          focus:outline-none focus:ring-1
          disabled:cursor-not-allowed disabled:bg-gray-100 disabled:text-gray-500
          ${error
            ? "border-red-300 focus:border-red-500 focus:ring-red-500"
            : "border-gray-300 focus:border-indigo-500 focus:ring-indigo-500"}
          ${className}`}
        {...rest}
      >
        {placeholder && <option value="">{placeholder}</option>}
        {options
          ? options.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))
          : children}
      </select>
      {error && (
        <p id={`${selectId}-error`} className="mt-1 text-sm text-red-600">
          {error}
        </p>
      )}
      {!error && helperText && (
        <p id={`${selectId}-helper`} className="mt-1 text-sm text-gray-500">
          {helperText}
        </p>
      )}
    </div>
  );
});

export default Select;
