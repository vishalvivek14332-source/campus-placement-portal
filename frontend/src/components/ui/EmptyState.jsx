/**
 * EmptyState — placeholder shown when a list/section has no data.
 *
 * `illustration` accepts any ReactNode (an SVG, emoji, etc.); a
 * generic inbox icon is used when omitted.
 *
 * @param {{
 *   title: string,
 *   description?: string,
 *   illustration?: import("react").ReactNode,
 *   action?: import("react").ReactNode,
 *   className?: string,
 * }} props
 */
export default function EmptyState({ title, description, illustration, action, className = "" }) {
  return (
    <div className={`flex flex-col items-center justify-center py-12 text-center ${className}`}>
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-gray-100 text-gray-400">
        {illustration ?? (
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} className="h-8 w-8">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M3 7l1.5-3h15L21 7m-18 0v11a2 2 0 002 2h14a2 2 0 002-2V7m-18 0h18M9 12h6"
            />
          </svg>
        )}
      </div>

      <h3 className="mt-4 text-sm font-semibold text-gray-900">{title}</h3>
      {description && <p className="mt-1 max-w-sm text-sm text-gray-500">{description}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
