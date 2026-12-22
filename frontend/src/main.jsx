import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import Access from './Access.jsx';
import { lazy, Suspense } from 'react';
import { Loading } from './ui';
export const App = lazy(() => import('./App.jsx'));

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <Suspense fallback={<Loading />}>
      <Access>
        <App />
      </Access>
    </Suspense>
  </StrictMode>,
);
import './public.css';
