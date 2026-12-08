import "@tanstack/react-router";

declare module "@tanstack/react-router" {
  interface HistoryState {
    /** Motivo mostrado na entrada após sessão expirada; vai no estado do histórico, nunca na URL. */
    motivo?: string;
    /** Success notice shown on the sign-in page (e.g. password created). */
    aviso?: string;
    /** Lista de onde a página do cliente foi aberta, para o "Voltar à carteira". */
    voltar?: string;
  }
}
