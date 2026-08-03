import { forwardRef, useId } from "react";

/**
 * Textarea — labeled multi-line text input. forwardRef so
 * react-hook-form's register() ref can attach directly.
 *
 * @param {{
 *   label?: string, helperText?: string, error?: string,
 *   required?: boolean, disabled?: boolean, className?: string,
 * } & import("react").TextareaHTMLAttributes<HTMLTextAreaElement>} props
 */
const Textarea = forwardRef(function Textarea(
  { label, helperText, error, required = false, disabled = false, className = "", id, rows = 4, ...rest },
  ref
) {
  const autoId = useId();
  const textareaId = id ?? autoId;

  return (
    <div>
      {label && (
        <label htmlFor={textareaId} className="block text-sm font-medium text-gray-700">
          {label}
          {required && <span className="ml-0.5 text-red-500">*</span>}
        </label>
      )}
      <textarea
        ref={ref}
        id={textareaId}
        rows={rows}
        disabled={disabled}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${textareaId}-error` : helperText ? `${textareaId}-helper` : undefined}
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
        <p id={`${textareaId}-error`} className="mt-1 text-sm text-red-600">
          {error}
        </p>
      )}
      {!error && helperText && (
        <p id={`${textareaId}-helper`} className="mt-1 text-sm text-gray-500">
          {helperText}
        </p>
      )}
    </div>
  );
});

export default Textarea;
