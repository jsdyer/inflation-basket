// Yesterday's Groceries prices each line in thousandths of a dollar.
export function readReceipt(hash, annual) {
  const values = new URLSearchParams(hash.slice(1));
  const raw = values.get("receipt"), from = values.get("from"), to = values.get("to");
  if (!/^[1-9]\d{0,14}$/.test(raw) || !Object.hasOwn(annual, from) ||
      (to !== "latest" && !Object.hasOwn(annual, to))) return null;
  return {amount: Number(raw) / 1000, from, to};
}
