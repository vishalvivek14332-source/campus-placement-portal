/**
 * Utility function to extract human-readable error messages from API calls / Axios errors.
 *
 * @param {any} err - The error object thrown (AxiosError, Error, or custom)
 * @param {string} fallback - Fallback message if no specific error message can be extracted
 * @returns {string} Human-readable error string
 */
export function extractErrorMessage(err, fallback = "An unexpected error occurred.") {
  const data = err?.response?.data;

  // 1. Check for field-level validation error details from backend (Marshmallow)
  if (data?.details) {
    if (typeof data.details === "string") {
      return data.details;
    }
    if (Array.isArray(data.details)) {
      return data.details.join(", ");
    }
    if (typeof data.details === "object" && Object.keys(data.details).length > 0) {
      const messages = [];
      for (const [field, errs] of Object.entries(data.details)) {
        const fieldName = field.replace(/_/g, " ");
        const formattedField = fieldName.charAt(0).toUpperCase() + fieldName.slice(1);
        const errText = Array.isArray(errs) ? errs.join(", ") : String(errs);
        messages.push(`${formattedField}: ${errText}`);
      }
      if (messages.length > 0) {
        return messages.join(" | ");
      }
    }
  }

  // 2. Check for backend response message (e.g. { message: "Email already exists" })
  // Skip if it's generic "Validation failed." and we didn't get details above
  if (data?.message && data.message !== "Validation failed.") {
    return data.message;
  }

  // 3. Check for backend error label (e.g. { error: "INVALID_CREDENTIALS" })
  if (typeof data?.error === "string" && data.error !== "VALIDATION_ERROR") {
    return data.error;
  }

  // 4. Return backend message if present
  if (data?.message) {
    return data.message;
  }

  // 5. Standard Error object message (e.g. Network Error)
  if (err?.message) {
    return err.message;
  }

  return fallback;
}
