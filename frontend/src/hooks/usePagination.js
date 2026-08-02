import { useState, useCallback } from "react";

import { DEFAULT_PAGE_SIZE } from "../utils/constants";

/**
 * usePagination() — local page/per_page state shared by list pages
 * (jobs, applications, interviews, notifications, admin search, ...).
 *
 * Does not fetch data itself — pairs with a service call in the page
 * component that owns the request.
 */
export function usePagination(initialPerPage = DEFAULT_PAGE_SIZE) {
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(initialPerPage);

  const nextPage = useCallback(() => setPage((p) => p + 1), []);
  const prevPage = useCallback(() => setPage((p) => Math.max(1, p - 1)), []);
  const reset = useCallback(() => setPage(1), []);

  return { page, perPage, setPage, setPerPage, nextPage, prevPage, reset };
}
