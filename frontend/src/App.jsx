import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import OnboardingModal from './components/OnboardingModal';
import Sidebar from './components/Sidebar';
import Topbar from './components/Topbar';
import { AppProvider, useApp } from './context/AppContext';
import { AuthProvider } from './context/AuthContext';
import AccountPage from './pages/AccountPage';
import AdminPage from './pages/AdminPage';
import AiAgentPage from './pages/AiAgentPage';
import AuthPage from './pages/AuthPage';
import BillingPage from './pages/BillingPage';
import DashboardPage from './pages/DashboardPage';
import LearnPage from './pages/LearnPage';
import MarketsPage from './pages/MarketsPage';
import OrdersPage from './pages/OrdersPage';
import PortfolioPage from './pages/PortfolioPage';
import PositionsPage from './pages/PositionsPage';
import PricingPage from './pages/PricingPage';
import RiskPage from './pages/RiskPage';
import SettingsPage from './pages/SettingsPage';
import SignalsPage from './pages/SignalsPage';
import SupportPage from './pages/SupportPage';
import TradesPage from './pages/TradesPage';

export function AppLayout() {
  const { onboardingOpen, completeOnboarding } = useApp();

  return (
    <div className="app-shell">
      <Sidebar />
      <div className="main-area">
        <Topbar />
        <main className="content-container">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/markets" element={<MarketsPage />} />
            <Route path="/ai-insights" element={<AiAgentPage />} />
            <Route path="/ai-agent" element={<AiAgentPage />} />
            <Route path="/portfolio" element={<PortfolioPage />} />
            <Route path="/learn" element={<LearnPage />} />
            <Route path="/signals" element={<SignalsPage />} />
            <Route path="/positions" element={<PositionsPage />} />
            <Route path="/orders" element={<OrdersPage />} />
            <Route path="/trades" element={<TradesPage />} />
            <Route path="/risk" element={<RiskPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/login" element={<AuthPage defaultMode="login" />} />
            <Route path="/register" element={<AuthPage defaultMode="register" />} />
            <Route path="/pricing" element={<PricingPage />} />
            <Route path="/billing" element={<BillingPage />} />
            <Route path="/account" element={<AccountPage />} />
            <Route path="/support" element={<SupportPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
      <OnboardingModal open={onboardingOpen} onClose={completeOnboarding} />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppProvider>
          <AppLayout />
        </AppProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
