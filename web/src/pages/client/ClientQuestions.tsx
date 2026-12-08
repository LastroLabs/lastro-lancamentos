import { useEffect, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components } from "../../api/schema";
import { Banner } from "../../components/Banner";
import { Icon, type IconName } from "../../components/Icon";
import { copy } from "../../copy";
import { formatDay } from "../../format/formatDate";
import { formatMoney } from "../../format/formatMoney";

type QuestionsView = components["schemas"]["QuestionsViewResponse"];

/** One icon per kind of answer, so the client can recognise an option without reading it all. */
const OPTION_ICONS: Record<string, IconName> = {
  receita: "coin",
  despesa: "cart",
  socio: "user",
  transferencia: "swap",
  emprestimo: "bank",
  nao_sei: "help",
};

export interface ClientQuestionsProps {
  apiClient?: ApiClient;
  code?: string;
  refreshKey?: number;
}

/** Show the monthly questions and let the client answer each group through the public link. */
export function ClientQuestions({ apiClient, code, refreshKey }: ClientQuestionsProps) {
  const [view, setView] = useState<QuestionsView | null>(null);
  const [error, setError] = useState("");
  const [answered, setAnswered] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [answerVersion, setAnswerVersion] = useState(0);
  const [pollVersion, setPollVersion] = useState(0);

  // biome-ignore lint/correctness/useExhaustiveDependencies: these versions intentionally trigger a fresh request.
  useEffect(() => {
    if (!apiClient || !code) return;
    let active = true;
    const client = apiClient;
    const linkCode = code;

    async function load() {
      try {
        const {
          data,
          error: problem,
          response,
        } = await client.GET("/api/v1/publico/{code}/questions", { params: { path: { code: linkCode } } });
        if (!active) return;
        if (!data) {
          setError(response.status === 404 ? copy.client.invalidLink : problemMessage(problem, response));
          return;
        }
        setError("");
        setView(data);
      } catch {
        if (active) setError(copy.general.networkError);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [apiClient, code, refreshKey, answerVersion, pollVersion]);

  // biome-ignore lint/correctness/useExhaustiveDependencies: pollVersion schedules the next check while classifying.
  useEffect(() => {
    if (view?.status !== "classificando") return;
    const timer = setTimeout(() => setPollVersion((version) => version + 1), 3000);
    return () => clearTimeout(timer);
  }, [view?.status, pollVersion]);

  async function answer(questionId: string, kind: string) {
    if (!apiClient || !code || busyId) return;
    setBusyId(questionId);
    setError("");
    setAnswered("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/publico/{code}/questions/{question_id}/answer", {
        params: { path: { code, question_id: questionId } },
        body: { kind: kind as "receita" | "despesa" | "socio" | "transferencia" | "emprestimo" | "nao_sei" },
      });
      if (data) {
        setAnswered(copy.questions.answered);
        setAnswerVersion((version) => version + 1);
      } else {
        setError(response.status === 404 ? copy.client.invalidLink : problemMessage(problem, response));
      }
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="client-questions">
      <h2>{copy.questions.title}</h2>
      {error && <Banner role="alert">{error}</Banner>}
      {answered && (
        <Banner kind="success" role="status">
          {answered}
        </Banner>
      )}
      {!view && !error && <p role="status">{copy.questions.loading}</p>}
      {view?.status === "classificando" && <p role="status">{copy.questions.classifying}</p>}
      {view?.status === "pronto" && view.questions.length === 0 && <p role="status">{copy.questions.empty}</p>}
      {view?.status === "pronto" &&
        view.questions.map((question) => (
          <article className="question-card" key={question.question_id}>
            <h3>{question.description}</h3>
            <p className="question-total">{formatMoney(question.total_cents)}</p>
            <ul className="question-lines">
              {question.lines.map((line, index) => (
                // biome-ignore lint/suspicious/noArrayIndexKey: the API has no line ID and the rendered rows carry no local state.
                <li key={`${question.question_id}-${index}`}>
                  <span>{formatDay(line.posted_on)}</span>
                  <span>{line.description}</span>
                  <strong>{formatMoney(line.amount_cents)}</strong>
                </li>
              ))}
            </ul>
            <div className="question-options">
              {question.options.map((option) => (
                <button
                  className="button"
                  type="button"
                  key={option.kind}
                  disabled={busyId !== null}
                  onClick={() => void answer(question.question_id, option.kind)}
                >
                  {OPTION_ICONS[option.kind] && <Icon name={OPTION_ICONS[option.kind]} size={22} />}
                  {option.label}
                </button>
              ))}
            </div>
          </article>
        ))}
    </section>
  );
}
