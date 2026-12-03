import { EmptyState } from "../components/EmptyState";
import { copy } from "../copy";

export function NotFound() {
  return (
    <main className="not-found">
      <EmptyState>{copy.general.notFound}</EmptyState>
    </main>
  );
}
