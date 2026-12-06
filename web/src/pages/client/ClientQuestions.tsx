import { copy } from "../../copy";

/** Slot for the public questions implemented by REV-02. */
export function ClientQuestions() {
  return (
    <section>
      <h2>{copy.questions.title}</h2>
    </section>
  );
}
