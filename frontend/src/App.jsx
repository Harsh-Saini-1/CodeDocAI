import { BrowserRouter, Routes, Route } from 'react-router-dom';
import DashboardLayout from './components/layout/DashboardLayout';
import Dashboard from './pages/Dashboard';
import AnalyzeRepository from './pages/AnalyzeRepository';
import GenerateDocumentation from './pages/GenerateDocumentation';
import DocumentationHistory from './pages/DocumentationHistory';
import { lazy, Suspense } from 'react';
const ProjectSummary = lazy(() => import('./pages/ProjectSummary'));
import ApiStatus from './pages/ApiStatus';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<DashboardLayout />}>
          <Route index path="/" element={<Dashboard />} />
          <Route path="/analyze" element={<AnalyzeRepository />} />
          <Route path="/generate" element={<GenerateDocumentation />} />
          <Route path="/history" element={<DocumentationHistory />} />
          <Route path="/summary" element={<Suspense fallback={<p>Loading charts...</p>}><ProjectSummary /></Suspense>} />
          <Route path="/status" element={<ApiStatus />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
