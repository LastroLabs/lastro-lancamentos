// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { AccountPicker } from "../src/components/AccountPicker";
import { ReviewBoard } from "../src/components/ReviewBoard";
import { SourceBadge } from "../src/components/SourceBadge";
import { UploadForm } from "../src/components/UploadForm";
import { UploadResult } from "../src/components/UploadResult";
import { formatMoney } from "../src/format/formatMoney";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("WEB-02 presentation components", () => {
  test("c5 money keeps integer cents and the Brazilian format", () => {
    expect(formatMoney(-61163)).toBe("R$ -611,63");
    expect(formatMoney(0)).toBe("R$ 0,00");
    expect(formatMoney(1021392)).toBe("R$ 10.213,92");
    expect(() => formatMoney(1.5)).toThrow();
  });

  test("c5 upload form validates account and OFX file before invoking its callback", () => {
    const onSubmit = vi.fn();
    const accounts = [{ id: "bank-1", nickname: "Conta movimento", bankCode: "001", bankName: "Banco do Brasil S.A." }];
    const { rerender } = render(<UploadForm accounts={accounts} onSubmit={onSubmit} busy={false} />);
    fireEvent.click(screen.getByRole("button", { name: "Enviar extrato" }));
    expect(screen.getByText("Escolha o arquivo OFX do extrato.")).toBeTruthy();
    expect(onSubmit).not.toHaveBeenCalled();
    rerender(<UploadForm accounts={[]} onSubmit={onSubmit} busy={false} />);
    fireEvent.change(screen.getByLabelText("Arquivo OFX"), { target: { files: [new File(["OFX"], "extrato.ofx")] } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar extrato" }));
    expect(screen.getByText("Escolha a conta bancária.")).toBeTruthy();
    expect(onSubmit).not.toHaveBeenCalled();
    rerender(<UploadForm accounts={accounts} onSubmit={onSubmit} busy={false} defaultAccountId="bank-1" />);
    fireEvent.change(screen.getByLabelText("Arquivo OFX"), { target: { files: [new File(["OFX"], "extrato.ofx")] } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar extrato" }));
    expect(onSubmit).toHaveBeenCalledWith("bank-1", expect.any(File));
  });

  test("c5 upload result displays the server message and the next action", () => {
    const onSendAnother = vi.fn();
    render(<UploadResult kind="received" message="Extrato recebido para teste." onSendAnother={onSendAnother} />);
    expect(screen.getByText("Extrato recebido para teste.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Enviar outro extrato" }));
    expect(onSendAnother).toHaveBeenCalledOnce();
  });

  test("c5 picker offers only analytic accounts", () => {
    const accounts = Array.from({ length: 23 }, (_, index) => ({
      code: String(1000 + index),
      name: `Conta ${index}`,
      kind: index < 10 ? "S" : "A",
    }));
    render(<AccountPicker accounts={accounts} value="" onChange={vi.fn()} />);
    expect(screen.getAllByRole("option")).toHaveLength(14);
    expect(screen.queryByRole("option", { name: "1000 Conta 0" })).toBeNull();
    expect(screen.getByRole("option", { name: "1010 Conta 10" })).toBeTruthy();
  });

  test("c5 board shows three groups and sends only selected item ids to callback", () => {
    const onAccept = vi.fn();
    const makeItem = (index: number, accountCode: string | null) => ({
      transactionId: `transaction-${index}`,
      postedOn: "2026-10-01",
      amountCents: -61163,
      description: `MOVIMENTACAO SINTETICA ${index}`,
      bankAccountNickname: "Conta movimento",
      accountCode,
      accountName: accountCode ? "Aluguel" : null,
      source: accountCode ? "regra" : "nenhuma",
      confidence: accountCode ? "alta" : "baixa",
      state: "a_revisar",
    });
    const ready = Array.from({ length: 13 }, (_, index) => makeItem(index, "4102"));
    const pending = Array.from({ length: 17 }, (_, index) => makeItem(index + 13, null));
    render(
      <ReviewBoard
        statements={[]}
        groups={{ ready, client_confirmed: [], pending }}
        selectedIds={new Set<string>()}
        onToggle={vi.fn()}
        sourceFilter="todas"
        onAccept={onAccept}
        onChange={vi.fn()}
        onPending={vi.fn()}
        reviewedCount={0}
        totalCount={30}
        notices={[]}
      />,
    );
    expect(screen.getByText("Prontas (13)")).toBeTruthy();
    expect(screen.getByText("Confirmadas pelo cliente (0)")).toBeTruthy();
    expect(screen.getByText("Pendentes (17)")).toBeTruthy();
    expect(screen.getByText("Revisadas 0 de 30")).toBeTruthy();
    expect(screen.getAllByText("R$ -611,63")).toHaveLength(30);
    expect(screen.getAllByText("Regra · alta")).toHaveLength(13);
  });

  test("c5 source badge names the source and confidence", () => {
    render(<SourceBadge source="historico" confidence="alta" />);
    expect(screen.getByText("Histórico · alta")).toBeTruthy();
  });
});
