/**
 * Format a timestamp string into a human-readable date.
 */
export function formatDate(dateStr) {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleString();
}

/**
 * Truncate text to maxLength, appending ellipsis.
 */
export function truncate(text, maxLength = 100) {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength) + '…';
}

/**
 * Format a number to 1 decimal place.
 */
export function formatScore(score) {
  if (score === null || score === undefined) return '—';
  return Number(score).toFixed(1);
}

/**
 * Map final_status to display label.
 */
export function statusLabel(status) {
  if (status === 'approved') return 'Approved';
  if (status === 'needs_revision') return 'Needs Revision';
  return status || '—';
}

/**
 * Map quality_status to display label.
 */
export function qualityLabel(status) {
  if (status === 'high') return 'High';
  if (status === 'review_required') return 'Review Required';
  return status || '—';
}
