import { useEffect, useMemo, useState } from "react";

export function usePagination<T>(items: T[], initialPageSize = 15) {
  const [page, setPage] = useState(1);
  const [pageSize] = useState(initialPageSize);

  const totalCount = items.length;
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));

  useEffect(() => {
    if (page > totalPages) {
      setPage(1);
    }
  }, [page, totalPages]);

  const pageItems = useMemo(() => {
    const start = (page - 1) * pageSize;
    return items.slice(start, start + pageSize);
  }, [items, page, pageSize]);

  return {
    page,
    pageSize,
    totalCount,
    totalPages,
    pageItems,
    setPage,
  };
}
