import type { ApiClient } from "../../api/client";
import { copy } from "../../copy";

export interface ClientQuestionsProps {
  apiClient?: ApiClient;
  code?: string;
  refreshKey?: number;
}

/** Slot for the public questions implemented by REV-02. */
export function ClientQuestions(_props: ClientQuestionsProps) {
  return (
    <section className="client-questions">
      <h2>{copy.questions.title}</h2>
    </section>
  );
}
