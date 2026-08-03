import { useEffect } from "react";

const VARIANT_CLASSES = {
  success: "bg-green-600",
  warning: "bg-yellow-500",
  error: "bg-red-600",
  info: "bg-gray-900",
};

const ICON_PATHS = {
  success: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z",
  warning: "M12 9v3.75m0 3.75h.008v.008H12v-.008zM10.29 3.86L1.82 18a1.5 1.5 0 001.3 2.25h17.76a1.5 1.5 0 001.3-2.25L13.71 3.86a1.5 1.5 0 00-2.42 0z",
  error: "M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z",
  info: "M11.25 11.25l.041-.02a.75.75 0 011.063.852l-.708 2.836a.75.75 0 001.063.853l.041-.021M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9-3.75h.008v.008H12V8.25z",
};

/**
 * Toast — a single, self-dismissing notification.
 *
 * This is a controlled, presentational component: the caller owns the
 * list of active toasts (e.g. `useState([])` + a small id counter) and
 * renders one <Toast> per entry, typically inside <ToastContainer>.
 * There is no global toast store/context here — none was requested,
 * and adding one would mean a new file outside this task's scope.
 *
 * @param {{
 *   variant?: "success"|"warning"|"error"|"info",
 *   message: import("react").ReactNode,
 *   onClose?: () => void,
 *   duration?: number|null,
 * }} props
 */
export function Toast({ variant = "info", message, onClose, duration = 4000 }) {
  useEffect(() => {
    if (!duration || !onClose) return undefined;
    const timer = setTimeout(onClose, duration);
    return () => clearTimeout(timer);
  }, [duration, onClose]);

  return (
    <div
      role="status"
      className={`flex items-center gap-3 rounded-md px-4 py-3 text-sm text-white shadow-lg ${VARIANT_CLASSES[variant]}`}
    >
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} className="h-5 w-5 shrink-0">
        <path strokeLinecap="round" strokeLinejoin="round" d={ICON_PATHS[variant]} />
      </svg>
      <span className="flex-1">{message}</span>
      {onClose && (
        <button type="button" onClick={onClose} aria-label="Dismiss" className="shrink-0 opacity-80 hover:opacity-100">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-4 w-4">
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      )}
    </div>
  );
}

/**
 * ToastContainer — fixed-position stack for rendering multiple
 * <Toast> instances.
 *
 * @param {{ toasts: { id: string|number, variant?: string, message: import("react").ReactNode }[], onDismiss: (id: string|number) => void }} props
 */
export function ToastContainer({ toasts = [], onDismiss }) {
  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2">
      {toasts.map((toast) => (
        <Toast key={toast.id} variant={toast.variant} message={toast.message} onClose={() => onDismiss?.(toast.id)} />
      ))}
    </div>
  );
}

export default Toast;
