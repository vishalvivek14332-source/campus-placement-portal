const BASE_CLASS = "animate-pulse rounded bg-gray-200";

/**
 * Skeleton — placeholder loading block.
 *
 * @param {{
 *   variant?: "text"|"avatar"|"card"|"table-row",
 *   lines?: number,
 *   className?: string,
 * }} props
 */
export default function Skeleton({ variant = "text", lines = 3, className = "" }) {
  if (variant === "avatar") {
    return <div className={`${BASE_CLASS} h-10 w-10 rounded-full ${className}`} />;
  }

  if (variant === "card") {
    return (
      <div className={`rounded-lg border border-gray-200 bg-white p-6 shadow-sm ${className}`}>
        <div className={`${BASE_CLASS} h-5 w-1/3`} />
        <div className="mt-4 space-y-2">
          <div className={`${BASE_CLASS} h-4 w-full`} />
          <div className={`${BASE_CLASS} h-4 w-5/6`} />
          <div className={`${BASE_CLASS} h-4 w-3/4`} />
        </div>
      </div>
    );
  }

  if (variant === "table-row") {
    return (
      <div className={`flex items-center gap-4 border-b border-gray-100 px-4 py-3 ${className}`}>
        <div className={`${BASE_CLASS} h-4 w-1/6`} />
        <div className={`${BASE_CLASS} h-4 w-2/6`} />
        <div className={`${BASE_CLASS} h-4 w-1/6`} />
        <div className={`${BASE_CLASS} h-4 w-1/6`} />
      </div>
    );
  }

  // "text"
  return (
    <div className={`space-y-2 ${className}`}>
      {Array.from({ length: lines }).map((_, index) => (
        <div
          key={index}
          className={`${BASE_CLASS} h-4 ${index === lines - 1 ? "w-2/3" : "w-full"}`}
        />
      ))}
    </div>
  );
}
