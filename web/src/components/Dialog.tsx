import { type ReactNode, type RefObject, useEffect, useId, useRef } from "react";
import { copy } from "../copy";

export interface DialogProps {
  title: string;
  children: ReactNode;
  onClose: () => void;
  /** While saving, the dialog ignores every way of closing it. */
  busy: boolean;
  /** Element that opened the dialog; it gets the focus back. */
  opener: HTMLElement;
  /** Gets the focus back when the opener left the page. */
  fallbackFocusRef: RefObject<HTMLElement | null>;
  /** First field; without it the dialog itself is focused. */
  initialFocusRef?: RefObject<HTMLElement | null>;
}

/** Modal dialog on the native element. Render it only while it is open. */
export function Dialog({ title, children, onClose, busy, opener, fallbackFocusRef, initialFocusRef }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const pressedInside = useRef(false);
  const wasBusy = useRef(false);
  const titleId = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (!dialog.open) {
      // jsdom has no showModal.
      if (typeof dialog.showModal === "function") dialog.showModal();
      else dialog.setAttribute("open", "");
    }
    // Only after the dialog is open can its content take the focus.
    (initialFocusRef?.current ?? dialog).focus();
    return () => {
      const target = opener.isConnected ? opener : fallbackFocusRef.current;
      target?.focus();
    };
  }, [opener, fallbackFocusRef, initialFocusRef]);

  // A disabled button loses the focus; bring it back inside when saving ends.
  useEffect(() => {
    const dialog = ref.current;
    if (wasBusy.current && !busy && dialog && !dialog.contains(document.activeElement)) {
      (initialFocusRef?.current ?? dialog).focus();
    }
    wasBusy.current = busy;
  }, [busy, initialFocusRef]);

  function requestClose() {
    if (!busy) onClose();
  }

  return (
    <dialog
      ref={ref}
      className="dialog"
      aria-labelledby={titleId}
      tabIndex={-1}
      onKeyDown={(event) => {
        if (event.key !== "Escape") return;
        event.preventDefault();
        requestClose();
      }}
      onCancel={(event) => {
        event.preventDefault();
        requestClose();
      }}
      onClose={() => {
        // The browser may close the element on its own.
        const dialog = ref.current;
        if (!dialog || dialog.open) return;
        if (busy) dialog.showModal();
        else onClose();
      }}
      onPointerDown={(event) => {
        pressedInside.current = event.target !== ref.current;
      }}
      onClick={(event) => {
        // The content covers the whole box, so a click on the dialog itself is a click outside.
        // Selecting text inside and releasing outside must not close it.
        const startedInside = pressedInside.current;
        pressedInside.current = false;
        if (event.target === ref.current && !startedInside) requestClose();
      }}
    >
      <div className="dialog-panel">
        <header className="dialog-head">
          <h2 id={titleId}>{title}</h2>
          <button
            className="dialog-close"
            type="button"
            aria-label={copy.general.close}
            onClick={requestClose}
            disabled={busy}
          >
            <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>
        </header>
        {children}
      </div>
    </dialog>
  );
}
