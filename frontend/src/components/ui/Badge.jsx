const VARIANT_CLASSES = {
  success: "bg-green-50 text-green-700",
  warning: "bg-yellow-50 text-yellow-700",
  danger: "bg-red-50 text-red-700",
  info: "bg-blue-50 text-blue-700",
  secondary: "bg-gray-100 text-gray-600",
};

/**
 * Badge — small colored status pill.
 *
 * @param {{
 *   variant?: "success"|"warning"|"danger"|"info"|"secondary",
 *   className?: string,
 *   children?: import("react").ReactNode,
 * }} props
 */
export default function Badge({ variant = "secondary", className = "", children }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${VARIANT_CLASSES[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
