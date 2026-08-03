import { useEffect } from "react";

const SIZE_CLASSES = {
  sm: "max-w-sm",
  md: "max-w-md",
  lg: "max-w-lg",
  xl: "max-w-xl",
};

/**
 * Modal — reusable dialog overlay.
 *
 * Closes on Escape key and on overlay click (both toggleable), and
 * always offers an explicit close (X) button.
 *
 * @param {{
 *   isOpen: boolean,
 *   onClose: () => void,
 *   title?: import("react").ReactNode,
 *   size?: "sm"|"md"|"lg"|"xl",
 *   closeOnOverlayClick?: boolean,
 *   closeOnEscape?: boolean,
 *   footer?: import("react").ReactNode,
 *   children?: import("react").ReactNode,
 * }} props
 */
export default function Modal({
  isOpen,
  onClose,
  title,
  size = "md",
  closeOnOverlayClick = true,
  closeOnEscape = true,
  footer,
  children,
}) {
  useEffect(() => {
    if (!isOpen || !closeOnEscape) return undefined;

    function handleKeyDown(event) {
      if (event.key === "Escape") onClose?.();
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, closeOnEscape, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="fixed inset-0 bg-black/50"
        onClick={closeOnOverlayClick ? onClose : undefined}
        aria-hidden="true"
      />

      <div
        role="dialog"
        aria-modal="true"
        aria-label={typeof title === "string" ? title : undefined}
        className={`relative z-10 w-full ${SIZE_CLASSES[size]} rounded-lg bg-white shadow-xl`}
      >
        {(title || onClose) && (
          <div className="flex items-center justify-between border-b border-gray-100 px-5 py-4">
            {title && <h2 className="text-base font-semibold text-gray-900">{title}</h2>}
            {onClose && (
              <button
                type="button"
                onClick={onClose}
                aria-label="Close"
                className="rounded-md p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-5 w-5">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            )}
          </div>
        )}

        <div className="px-5 py-4">{children}</div>

        {footer && <div className="flex justify-end gap-3 border-t border-gray-100 px-5 py-4">{footer}</div>}
      </div>
    </div>
  );
}
