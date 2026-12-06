/** Format safe integer cents without converting through floating-point arithmetic. */
export function formatMoney(cents: number): string {
  if (!Number.isSafeInteger(cents)) throw new TypeError("Money must be safe integer cents");
  const absolute = BigInt(Math.abs(cents));
  const whole = (absolute / 100n).toLocaleString("pt-BR");
  const fraction = (absolute % 100n).toString().padStart(2, "0");
  return `R$ ${cents < 0 ? "-" : ""}${whole},${fraction}`;
}
