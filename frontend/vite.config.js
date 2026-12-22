import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  const key = env.VITE_SUPABASE_PUBLISHABLE_KEY;
  if (key && !key.startsWith('sb_publishable_')) {
    throw Error('The browser requires a Supabase publishable key.');
  }
  if (Object.keys(env).some((name) => /GEMINI|SERVICE_ROLE|SECRET|DATABASE_URL/.test(name))) {
    throw Error('Remove private values from VITE_ variables.');
  }
  return {
    build: {
      rolldownOptions: {
        output: {
          codeSplitting: {
            groups: [{ name: 'supabase', test: /node_modules[\\/]@supabase[\\/]/ }],
          },
        },
      },
    },
    plugins: [tailwindcss(), react()],
  };
});
