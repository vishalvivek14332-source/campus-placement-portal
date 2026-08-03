/**
 * Card — reusable content container with an optional header
 * (title/subtitle/actions) and a loading state (skeleton bars in
 * place of children).
 *
 * @param {{
 *   title?: import("react").ReactNode,
 *   subtitle?: import("react").ReactNode,
 *   actions?: import("react").ReactNode,
 *   isLoading?: boolean,
 *   className?: string,
 *   children?: import("react").ReactNode,
 * }} props
 */
export default function Card({ title, subtitle, actions, isLoading = false, className = "", children }) {
  const hasHeader = title || subtitle || actions;

  return (
    <section className={`rounded-lg border border-gray-200 bg-white p-6 shadow-sm ${className}`}>
      {hasHeader && (
        <div className="flex items-start justify-between gap-4">
          <div>
            {title && <h2 className="text-lg font-semibold text-gray-900">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-sm text-gray-500">{subtitle}</p>}
          </div>
          {actions && <div className="shrink-0">{actions}</div>}
        </div>
      )}

      <div className={hasHeader ? "mt-4" : undefined}>
        {isLoading ? (
          <div className="space-y-3">
            <div className="h-4 w-full animate-pulse rounded bg-gray-200" />
            <div className="h-4 w-5/6 animate-pulse rounded bg-gray-200" />
            <div className="h-4 w-3/4 animate-pulse rounded bg-gray-200" />
          </div>
        ) : (
          children
        )}
      </div>
    </section>
  );
}
