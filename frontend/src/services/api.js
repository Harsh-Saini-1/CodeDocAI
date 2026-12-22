import { auth } from './auth';
// Centralized API service layer
// All requests go through this module; never hardcode URLs in components.

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

/**
 * Parse a FastAPI error response into a human-readable string.
 */
function parseFastAPIError(status, data) {
  // FastAPI validation errors (422)
  if (data?.detail && Array.isArray(data.detail)) {
    return data.detail.map((e) => e.msg || JSON.stringify(e)).join('; ');
  }
  // Standard HTTPException detail string
  if (data?.detail) {
    return String(data.detail);
  }
  // Generic fallback
  return `HTTP ${status}: An unexpected error occurred.`;
}

/**
 * Core fetch wrapper with consistent error handling.
 * @param {string} path - API path, e.g. '/api/documentation/history'
 * @param {RequestInit} options - fetch options
 * @returns {Promise<any>} Parsed JSON response
 * @throws {Error} Descriptive error message
 */
export async function apiFetch(path, options = {}) {
  const url = `${BASE_URL}${path}`;

  const token = auth && (await auth.getSession()).data.session?.access_token;
  let response;
  try {
    response = await fetch(url, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...options.headers,
        ...(token ? {Authorization: 'Bearer '+token} : {}) },
    });
  } catch (networkError) {
    throw new Error(
      'Cannot reach the backend. Make sure the server is running at ' + BASE_URL
    );
  }

  let data;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    throw new Error(parseFastAPIError(response.status, data));
  }

  return data;
}

export { BASE_URL };

export async function pollJob(id,onProgress) {
  for (;;) {
    const job = await apiFetch('/api/jobs/'+encodeURIComponent(id));
    if (job.state === 'failed') throw Error(job.result.detail);
    if (job.state === 'complete') return job.result;
    onProgress(job.phase || 'Waiting for worker…');
    await new Promise(resolve => setTimeout(resolve, 2000));
  }
}

export async function startJob(kind, options, onProgress) {
  const job = await apiFetch('/api/jobs/'+kind,options);
  return pollJob(job.id,onProgress);
}
