/**
 * Extracts a human-readable Russian error message from FastAPI/Pydantic responses.
 * Handles both plain string `detail` and Pydantic v2 validation error arrays.
 */
export const extractApiError = (err: unknown, fallback = 'Произошла ошибка. Попробуйте снова.'): string => {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((d: { msg?: string; loc?: unknown[] }) => {
        const loc = Array.isArray(d.loc)
          ? d.loc.filter((l) => l !== 'body' && l !== '__root__').join('.')
          : '';
        const msg = d.msg ?? 'Ошибка валидации';
        return loc ? `${loc}: ${msg}` : msg;
      })
      .join('; ');
  }
  return fallback;
};
