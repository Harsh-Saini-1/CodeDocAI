import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;
if (Boolean(url) !== Boolean(key)) throw Error('Both Supabase settings are required.');
export const auth = url && key ? createClient(url, key).auth : null;
export async function getAutoConfirm() {
  if (!auth) return null;
  try {
    const response = await fetch(url.replace(/\/$/, '') + '/auth/v1/settings', {
      headers: { apikey: key },
      cache: 'no-store',
      signal: AbortSignal.timeout(5000),
    });
    if (!response.ok) return null;
    const settings = await response.json();
    return typeof settings.mailer_autoconfirm === 'boolean' ? settings.mailer_autoconfirm : null;
  } catch {
    // Signup can still proceed. Only Supabase can establish a session.
    return null;
  }
}
