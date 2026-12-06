const BRAZIL_TIME_ZONE = "America/Sao_Paulo";

export function formatDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) throw new RangeError("Invalid date");
  return new Intl.DateTimeFormat("pt-BR", {
    timeZone: BRAZIL_TIME_ZONE,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(date);
}

/** Hour and minute of an instant in Brasília time, `HH:MM`. */
export function formatTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) throw new RangeError("Invalid date");
  return new Intl.DateTimeFormat("pt-BR", {
    timeZone: BRAZIL_TIME_ZONE,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(date);
}

/** Calendar date `AAAA-MM-DD` as `DD/MM/AAAA`, rewritten as text so no time zone moves the day. */
export function formatDay(value: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  if (!match) throw new RangeError("Invalid calendar date");
  return `${match[3]}/${match[2]}/${match[1]}`;
}

export function previousPeriod(now: Date): string {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: BRAZIL_TIME_ZONE,
    year: "numeric",
    month: "2-digit",
  }).formatToParts(now);
  const year = Number(parts.find((part) => part.type === "year")?.value);
  const month = Number(parts.find((part) => part.type === "month")?.value);
  const previous = new Date(Date.UTC(year, month - 2, 1));
  return `${String(previous.getUTCMonth() + 1).padStart(2, "0")}/${previous.getUTCFullYear()}`;
}

const MONTH_NAMES = [
  "janeiro",
  "fevereiro",
  "março",
  "abril",
  "maio",
  "junho",
  "julho",
  "agosto",
  "setembro",
  "outubro",
  "novembro",
  "dezembro",
];

/** Competência `MM/AAAA` as the month name and the year; `null` if the text is not a competência. */
export function monthParts(period: string): { month: string; year: string } | null {
  const match = /^(0[1-9]|1[0-2])\/(\d{4})$/.exec(period);
  return match ? { month: MONTH_NAMES[Number(match[1]) - 1], year: match[2] } : null;
}
