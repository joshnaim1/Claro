import { Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import UploadScreen from './pages/UploadScreen';
import DiagnosisScreen from './pages/DiagnosisScreen';
import TransformationScreen from './pages/TransformationScreen';
import InsightsScreen from './pages/InsightsScreen';
import { DocumentProvider } from './utils/documentContext';
import { SkeletonStyles } from './components/Skeleton';

export default function App() {
  return (
    <DocumentProvider>
      <SkeletonStyles />
      <div className="flex min-h-screen bg-[#0f172a] text-[#f8fafc]">
        <Sidebar />
        <main className="ml-[200px] flex-1">
          <Routes>
            <Route path="/" element={<UploadScreen />} />
            <Route path="/scan/:id" element={<DiagnosisScreen />} />
            <Route path="/transform/:id" element={<TransformationScreen />} />
            <Route path="/insights" element={<InsightsScreen />} />
          </Routes>
        </main>
      </div>
    </DocumentProvider>
  );
}
