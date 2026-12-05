import accountant from "./accountant.json";
import chart from "./chart.json";
import client from "./client.json";
import exportCopy from "./export.json";
import general from "./general.json";
import manager from "./manager.json";
import questions from "./questions.json";

/** Every screen text. Each one is also listed in docs/design/microcopy.md. */
export const copy = { general, manager, accountant, client, chart, questions, export: exportCopy } as const;
