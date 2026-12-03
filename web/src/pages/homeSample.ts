/** Extrato de exemplo mostrado na página inicial. Dados fictícios. */
export const SAMPLE_ROWS = [
  { date: "01/10", description: "PIX RECEBIDO MERCADINHO SOL NASCENTE", value: "+2.380,00", tag: "tagSales" },
  { date: "01/10", description: "TARIFA PACOTE SERVICOS", value: "−49,90", tag: "tagFees" },
  { date: "02/10", description: "CREDITO CIELO VENDAS CARTAO", value: "+1.912,35", tag: "tagCard" },
  { date: "03/10", description: "BOLETO ENERGIA ELETRICA REGIONAL", value: "−712,18", tag: "tagEnergy" },
  { date: "05/10", description: "PIX RECEBIDO LIVIA C PRADO", value: "+180,00", tag: "question" },
  { date: "06/10", description: "DAS SIMPLES NACIONAL", value: "−1.486,23", tag: "tagTaxes" },
] as const;

export const SAMPLE_BALANCE = { start: "R$ 18.250,00", movements: "− 797,35", end: "R$ 17.452,65" };
