import { apiFetch, startJob } from './api';

/**
 * Generate documentation for a repository.
 * POST /api/documentation/generate
 */
export async function generateDocumentation({ repoPath, consent, includeExisting, maxItems, fileType }, onProgress) {
  return startJob('generate', {
    method: 'POST',
    body: JSON.stringify({
      repo_path: repoPath,
      consent,
      include_existing: includeExisting,
      max_items: maxItems,
      file_type: fileType,
    }),
  }, onProgress);
}

/**
 * Get documentation history.
 * GET /api/documentation/history
 * @param {string} [repository] - optional filter
 * @param {string} [status] - optional filter by final_status
 */
export async function getDocumentationHistory(repository, status) {
  const params = new URLSearchParams();
  if (repository) params.append('repository', repository);
  if (status) params.append('status', status);
  const qs = params.toString();
  return apiFetch('/api/documentation/history' + (qs ? '?' + qs : ''));
}

/**
 * Get documentation summary.
 * GET /api/documentation/summary
 * @param {string} [repository] - optional filter
 */
export async function getDocumentationSummary(repository) {
  const params = new URLSearchParams();
  if (repository) params.append('repository', repository);
  const qs = params.toString();
  return apiFetch('/api/documentation/summary' + (qs ? '?' + qs : ''));
}

/**
 * Health check.
 * GET /
 */
export async function getHealthCheck() {
  return apiFetch('/');
}
