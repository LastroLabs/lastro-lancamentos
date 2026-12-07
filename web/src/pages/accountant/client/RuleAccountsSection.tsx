import { useEffect, useId, useRef, useState } from "react";
import type { ApiClient } from "../../../api/client";
import type { components } from "../../../api/schema";
import { Banner } from "../../../components/Banner";
import { ListSkeleton } from "../../../components/ListSkeleton";
import { copy } from "../../../copy";
import type { Feedback } from "./feedback";

type LedgerAccount = components["schemas"]["LedgerAccountResponse"];

/** What a line shows: the saved account, or the code that left the chart. */
interface Chosen {
  code: string | null;
  name: string | null;
  missing: string | null;
}

type Group = "rule" | "partner";

interface Line {
  /** Also the id of the select. */
  id: string;
  group: Group;
  /** Kind of the rule, or direction of the partner, as the API names it. */
  key: string;
  label: string;
}

const text = copy.accountant;

/** The eleven lines, in order: the nine rule types and the two directions of the partner. */
const LINES: Line[] = [
  ["rule", "tarifa_bancaria", text.ruleKindBankFee],
  ["rule", "imposto", text.ruleKindTax],
  ["rule", "iof", text.ruleKindIof],
  ["rule", "aplicacao", text.ruleKindInvestment],
  ["rule", "maquininha", text.ruleKindCardMachine],
  ["rule", "transferencia", text.ruleKindOwnTransfer],
  ["rule", "receita", text.ruleKindIncome],
  ["rule", "despesa", text.ruleKindExpense],
  ["rule", "emprestimo", text.ruleKindLoan],
  ["partner", "entrada", text.ruleKindPartnerInflow],
  ["partner", "saida", text.ruleKindPartnerOutflow],
].map(([group, key, label]) => ({
  id: `${group}-account-${key}`,
  group: group as Group,
  key,
  label,
}));

const NOT_CHOSEN: Chosen = { code: null, name: null, missing: null };

interface Reading {
  chosen: Record<string, Chosen>;
  chart: LedgerAccount[];
}

export interface RuleAccountsSectionProps {
  apiClient: ApiClient;
  clientId: string;
  feedback: Feedback;
}

/**
 * Accounts of the rules and of the partners of one client (CAD-09). It starts closed and calls
 * nothing until opened (plan D1); each line is saved on its own (plan D2).
 */
export function RuleAccountsSection({ apiClient, clientId, feedback }: RuleAccountsSectionProps) {
  const [open, setOpen] = useState(false);
  // `null` while reading, and after a failed reading (the page already shows the error).
  const [reading, setReading] = useState<Reading | null>(null);
  const [failed, setFailed] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState<string | null>(null);
  const titleId = useId();
  const bodyId = useId();
  const latestFeedback = useRef(feedback);
  latestFeedback.current = feedback;

  useEffect(() => {
    if (!open) return;
    let alive = true;
    const path = { params: { path: { client_id: clientId } } };
    Promise.all([
      apiClient.GET("/api/v1/clients/{client_id}/rule-accounts", path),
      apiClient.GET("/api/v1/clients/{client_id}/chart-of-accounts", path),
    ])
      .then(([rules, chart]) => {
        if (!alive) return;
        if (!rules.data) {
          setFailed(true);
          latestFeedback.current.problem(rules.error, rules.response);
          return;
        }
        if (!chart.data) {
          setFailed(true);
          latestFeedback.current.problem(chart.error, chart.response);
          return;
        }
        const chosen: Record<string, Chosen> = {};
        for (const rule of rules.data.rules) {
          chosen[`rule-account-${rule.kind}`] = {
            code: rule.account_code,
            name: rule.account_name,
            missing: rule.missing_code,
          };
        }
        const { inflow, outflow } = rules.data.partner_accounts;
        const analytic = chart.data.filter((account) => account.kind === "A");
        for (const [direction, code] of [
          ["entrada", inflow],
          ["saida", outflow],
        ] as const) {
          // The API sends only the code of the partner lines: the name is in the chart.
          const found = analytic.find((account) => account.classification === code);
          chosen[`partner-account-${direction}`] = {
            code: found?.classification ?? null,
            name: found?.name ?? null,
            missing: null,
          };
        }
        setDrafts(Object.fromEntries(LINES.map((line) => [line.id, chosen[line.id]?.code ?? ""])));
        setReading({ chosen, chart: analytic });
      })
      .catch(() => {
        if (!alive) return;
        setFailed(true);
        latestFeedback.current.network();
      });
    return () => {
      // Hiding the section throws the reading away: nothing old is shown on the next opening.
      alive = false;
      setReading(null);
      setFailed(false);
    };
  }, [open, apiClient, clientId]);

  async function save(line: Line) {
    const code = drafts[line.id];
    if (!code) return;
    feedback.start();
    setSaving(line.id);
    const options = { body: { account_code: code } };
    try {
      const { data, error, response } =
        line.group === "rule"
          ? await apiClient.PUT("/api/v1/clients/{client_id}/rule-accounts/{kind}", {
              ...options,
              params: { path: { client_id: clientId, kind: line.key } },
            })
          : await apiClient.PUT("/api/v1/clients/{client_id}/partner-accounts/{direction}", {
              ...options,
              params: { path: { client_id: clientId, direction: line.key } },
            });
      if (data) {
        setReading((current) =>
          current
            ? {
                ...current,
                chosen: {
                  ...current.chosen,
                  [line.id]: { code: data.account_code, name: data.account_name, missing: null },
                },
              }
            : current,
        );
        feedback.done(text.ruleAccountsSaved);
      } else feedback.problem(error, response);
    } catch {
      feedback.network();
    } finally {
      setSaving(null);
    }
  }

  function shownAccount(chosen: Chosen): string {
    if (chosen.code) return `${chosen.code} ${chosen.name ?? ""}`.trim();
    if (chosen.missing) return text.ruleAccountsLeftChart.replace("{code}", chosen.missing);
    return text.ruleAccountsNotSet;
  }

  const noChart = reading !== null && reading.chart.length === 0;

  return (
    <section className="card rule-accounts" aria-labelledby={titleId}>
      <div className="card-head">
        <h2 id={titleId}>{text.ruleAccountsTitle}</h2>
        <button
          className="button"
          type="button"
          aria-expanded={open}
          aria-controls={open ? bodyId : undefined}
          onClick={() => setOpen((current) => !current)}
        >
          {open ? text.ruleAccountsHide : text.ruleAccountsShow}
        </button>
      </div>
      {open && (
        <div className="reveal">
          <div className="reveal-inner" id={bodyId}>
            {reading === null && !failed && <ListSkeleton rows={4} />}
            {reading !== null && (
              <div className="rule-body">
                {noChart && <Banner kind="warning">{text.ruleAccountsNoChart}</Banner>}
                <table className="data-table rule-table" aria-labelledby={titleId}>
                  <thead>
                    <tr>
                      <th scope="col">{text.ruleAccountsColType}</th>
                      <th scope="col">{text.ruleAccountsColCurrent}</th>
                      <th scope="col">{text.ruleAccountsColChoose}</th>
                      <th scope="col">
                        <span className="sr-only">{text.ruleAccountsSave}</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {LINES.map((line) => {
                      const chosen = reading.chosen[line.id] ?? NOT_CHOSEN;
                      const draft = drafts[line.id] ?? "";
                      return (
                        <tr key={line.id}>
                          <td className="cell-wrap" data-l={text.ruleAccountsColType}>
                            {line.label}
                          </td>
                          <td className="cell-wrap" data-l={text.ruleAccountsColCurrent}>
                            <span
                              className="state-chip rule-state"
                              data-state={chosen.code ? "indicada" : chosen.missing ? "saiu" : undefined}
                            >
                              {shownAccount(chosen)}
                            </span>
                          </td>
                          <td className="rule-pick" data-l={text.ruleAccountsColChoose}>
                            <label className="sr-only" htmlFor={line.id}>
                              {text.ruleAccountsSelectLabel.replace("{tipo}", line.label)}
                            </label>
                            <select
                              id={line.id}
                              className="picker"
                              value={draft}
                              disabled={noChart || saving === line.id}
                              onChange={(event) =>
                                setDrafts((current) => ({ ...current, [line.id]: event.target.value }))
                              }
                            >
                              <option value="">{text.chooseLedgerAccount}</option>
                              {reading.chart.map((account) => (
                                <option key={account.id} value={account.classification}>
                                  {`${account.classification} ${account.name}`}
                                </option>
                              ))}
                            </select>
                          </td>
                          <td className="cell-action">
                            <button
                              className="button button-small"
                              type="button"
                              aria-label={`${text.ruleAccountsSave}: ${line.label}`}
                              disabled={noChart || saving === line.id || draft === "" || draft === (chosen.code ?? "")}
                              onClick={() => void save(line)}
                            >
                              {text.ruleAccountsSave}
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
