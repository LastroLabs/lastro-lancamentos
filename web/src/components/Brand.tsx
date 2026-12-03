import { copy } from "../copy";

export function Brand() {
  return (
    <span className="brand">
      <svg className="brand-mark" viewBox="0 0 48 48" aria-hidden="true" focusable="false">
        <path d="M4 10L10 4H26V22H44V38L38 44H4Z" fill="currentColor" />
        <path d="M30 7L33 4H44V15L41 18H30Z" fill="var(--light)" />
      </svg>
      <span>{copy.general.brand}</span>
    </span>
  );
}
