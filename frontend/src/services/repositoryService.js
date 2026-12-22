import { startJob } from './api';

/**
 * Analyze a repository.
 * POST /api/repository/analyze
 * @param {string} repoPath
 * @param {string} fileType - 'all' | 'application' | 'tests'
 */
export async function analyzeRepository(repoPath, fileType = 'all', onProgress) {
  return startJob('analyze', {
    method: 'POST',
    body: JSON.stringify({ repo_path: repoPath, file_type: fileType }),
  }, onProgress);
}
