/** Builds a page-number list with ellipsis markers for large ranges. */
function buildPageList(page, totalPages) {
  const delta = 1;
  const range = [];
  const withEllipsis = [];
  let lastAdded;

  for (let i = 1; i <= totalPages; i += 1) {
    if (i === 1 || i === totalPages || (i >= page - delta && i <= page + delta)) {
      range.push(i);
    }
  }

  for (const i of range) {
    if (lastAdded !== undefined && i - lastAdded > 1) {
      withEllipsis.push("…");
    }
    withEllipsis.push(i);
    lastAdded = i;
  }

  return withEllipsis;
}

const buttonBase =
  "inline-flex h-8 min-w-[2rem] items-center justify-center rounded-md px-2 text-sm font-medium " +
  "disabled:cursor-not-allowed disabled:opacity-50";

/**
 * Pagination — previous/next controls plus numbered page buttons
 * (with ellipsis for large ranges).
 *
 * @param {{
 *   page: number,
 *   totalPages: number,
 *   onPageChange: (page: number) => void,
 *   className?: string,
 * }} props
 */
export default function Pagination({ page, totalPages, onPageChange, className = "" }) {
  if (totalPages <= 1) return null;

  const pages = buildPageList(page, totalPages);

  return (
    <nav aria-label="Pagination" className={`flex items-center justify-center gap-1 ${className}`}>
      <button
        type="button"
        onClick={() => onPageChange(Math.max(1, page - 1))}
        disabled={page <= 1}
        className={`${buttonBase} border border-gray-300 text-gray-600 hover:bg-gray-50`}
      >
        Previous
      </button>

      {pages.map((entry, index) =>
        entry === "…" ? (
          <span key={`ellipsis-${index}`} className="px-1 text-sm text-gray-400">
            …
          </span>
        ) : (
          <button
            key={entry}
            type="button"
            onClick={() => onPageChange(entry)}
            aria-current={entry === page ? "page" : undefined}
            className={`${buttonBase} ${
              entry === page
                ? "bg-indigo-600 text-white"
                : "border border-gray-300 text-gray-600 hover:bg-gray-50"
            }`}
          >
            {entry}
          </button>
        )
      )}

      <button
        type="button"
        onClick={() => onPageChange(Math.min(totalPages, page + 1))}
        disabled={page >= totalPages}
        className={`${buttonBase} border border-gray-300 text-gray-600 hover:bg-gray-50`}
      >
        Next
      </button>
    </nav>
  );
}
