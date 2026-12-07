/** How the sections of the client page report to the page (messages live in `ClientDetails`). */
export interface Feedback {
  /** Clears the previous messages before a new action. */
  start: () => void;
  /** An error answer of the API: the page shows its text, or goes to the sign-in on 401. */
  problem: (problem: unknown, response: Response) => void;
  network: () => void;
  done: (message: string) => void;
}
