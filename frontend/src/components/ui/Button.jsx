import { forwardRef } from "react";

const VARIANT_CLASSES = {
  primary: "bg-indigo-600 text-white hover:bg-indigo-500 focus-visible:ring-indigo-500",
  secondary: "bg-gray-100 text-gray-800 hover:bg-gray-200 focus-visible:ring-gray-400",
  success: "bg-green-600 text-white hover:bg-green-500 focus-visible:ring-green-500",
  danger: "bg-red-600 text-white hover:bg-red-500 focus-visible:ring-red-500",
  outline: "border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 focus-visible:ring-indigo-500",
  ghost: "bg-transparent text-gray-700 hover:bg-gray-100 focus-visible:ring-indigo-500",
};

const SIZE_CLASSES = {
  sm: "px-3 py-1.5 text-xs gap-1.5",
  md: "px-4 py-2 text-sm gap-2",
  lg: "px-5 py-2.5 text-base gap-2.5",
};

function Spinner({ className = "h-4 w-4" }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={`animate-spin ${className}`} aria-hidden="true">
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" className="opacity-25" />
      <path d="M22 12a10 10 0 00-10-10" stroke="currentColor" strokeWidth="4" strokeLinecap="round" className="opacity-75" />
    </svg>
  );
}

/**
 * Button — the app's primary action primitive.
 *
 * @param {{
 *   variant?: "primary"|"secondary"|"success"|"danger"|"outline"|"ghost",
 *   size?: "sm"|"md"|"lg",
 *   isLoading?: boolean,
 *   leftIcon?: import("react").ReactNode,
 *   rightIcon?: import("react").ReactNode,
 *   disabled?: boolean,
 *   className?: string,
 *   children?: import("react").ReactNode,
 * } & import("react").ButtonHTMLAttributes<HTMLButtonElement>} props
 */
const Button = forwardRef(function Button(
  {
    variant = "primary",
    size = "md",
    isLoading = false,
    leftIcon,
    rightIcon,
    disabled = false,
    className = "",
    type = "button",
    children,
    ...rest
  },
  ref
) {
  const isDisabled = disabled || isLoading;

  return (
    <button
      ref={ref}
      type={type}
      disabled={isDisabled}
      aria-busy={isLoading}
      className={`inline-flex items-center justify-center rounded-md font-semibold shadow-sm
        transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-2
        disabled:cursor-not-allowed disabled:opacity-60
        ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
      {...rest}
    >
      {isLoading && <Spinner className={size === "sm" ? "h-3.5 w-3.5" : "h-4 w-4"} />}
      {!isLoading && leftIcon}
      {children}
      {!isLoading && rightIcon}
    </button>
  );
});

export default Button;
