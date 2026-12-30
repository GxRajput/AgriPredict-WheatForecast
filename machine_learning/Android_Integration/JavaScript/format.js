/** Small formatting helpers for the React Native demo (plain JavaScript, no TypeScript). */

export function formatPrice(value) {
  if (value === null || value === undefined) return '--';
  const n = Number(value);
  if (!Number.isFinite(n)) return '--';
  return `Rs ${n.toLocaleString('en-PK', { maximumFractionDigits: 0 })}`;
}

export function formatSignedChange(changePct) {
  if (changePct === null || changePct === undefined) return '';
  const n = Number(changePct);
  const sign = n > 0 ? '+' : '';
  return `${sign}${n.toFixed(2)}%`;
}

export function trendLabel(trend) {
  if (trend === 'increasing') return 'Upward';
  if (trend === 'decreasing') return 'Downward';
  return 'Stable';
}

export function trendLabelUrdu(trend) {
  if (trend === 'increasing') return 'بڑھتی ہوئی';
  if (trend === 'decreasing') return 'گھٹتی ہوئی';
  return 'مستحکم';
}
