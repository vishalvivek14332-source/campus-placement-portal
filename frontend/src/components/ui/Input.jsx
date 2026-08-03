import { forwardRef, useId } from "react";

/**
 * Input — labeled text input. forwardRef so react-hook-form's
 * register() ref can attach directly.
 *
 * @param {{
 *   label?: string, helperText?: string, error?: string,
 *   required?: boolean, disabled?: boolean, className?: string,
 * } & import("react").InputHTMLAttributes<HTMLInputElement>} props
 */
const Input = forwardRef(function Input(
  { label, helperText, error, required = false, disabled = false, className = "", id, ...rest },
  ref
) {
  const autoId = useId();
  const inputId = id ?? autoId;

  return (
    <div>
      {label && (
        <label htmlFor={inputId} className="block text-sm font-medium text-gray-700">
          {label}
          {required && <span className="ml-0.5 text-red-500">*</span>}
        </label>
      )}
      <input
        ref={ref}
        id={inputId}
        disabled={disabled}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${inputId}-error` : helperText ? `${inputId}-helper` : undefined}
        className={`mt-1 block w-full rounded-md border px-3 py-2 text-sm shadow-sm
          focus:outline-none focus:ring-1
          disabled:cursor-not-allowed disabled:bg-gray-100 disabled:text-gray-500
          ${error
            ? "border-red-300 focus:border-red-500 focus:ring-red-500"
            : "border-gray-300 focus:border-indigo-500 focus:ring-indigo-500"}
          ${className}`}
        {...rest}
      />
      {error && (
        <p id={`${inputId}-error`} className="mt-1 text-sm text-red-600">
          {error}
        </p>
      )}
      {!error && helperText && (
        <p id={`${inputId}-helper`} className="mt-1 text-sm text-gray-500">
          {helperText}
        </p>
      )}
    </div>
  );
});

export default Input;
