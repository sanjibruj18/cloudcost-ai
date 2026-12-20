// Small formatting helpers shared by the screens.
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function money(value) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(Number(value));
}

export function count(value) {
  return Number(value).toLocaleString("en-US");
}

// "2024-03-15" -> "Mar 24" (month and two-digit year, for chart axes)
export function monthLabel(iso) {
  const [year, month] = String(iso).split("-");
  return `${MONTHS[Number(month) - 1] || month} ${String(year).slice(2)}`;
}