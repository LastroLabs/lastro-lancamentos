/** The API sends the 14 characters without punctuation; the base may have letters (CAD-01). */
const CNPJ = /^([A-Z0-9]{2})([A-Z0-9]{3})([A-Z0-9]{3})([A-Z0-9]{4})([0-9]{2})$/;

/** Display mask only. A value outside the 14-character pattern is shown as it came. */
export function formatCnpj(value: string): string {
  return value.replace(CNPJ, "$1.$2.$3/$4-$5");
}
