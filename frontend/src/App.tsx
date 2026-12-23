import React from 'react';
import { Layout } from './components/Layout';
import { LoginGate } from './components/LoginGate';
import { AppProvider, useApp } from './context/AppContext';
import { ATSScanner } from './pages/ATSScanner';
import { Analytics } from './pages/Analytics';
import { CareerToolkit } from './pages/CareerToolkit';
import { JobMatches } from './pages/JobMatches';
import { Onboarding } from './pages/Onboarding';
import { OutreachQueue } from './pages/OutreachQueue';
import { TailorStudio } from './pages/TailorStudio';
import { Tracker } from './pages/Tracker';

const ActiveScreen: React.FC = () => {
  const { activeTab } = useApp();
  return (
    <div key={activeTab} className="animate-fade-up">
      {activeTab === 'onboarding' && <Onboarding />}
      {activeTab === 'matches' && <JobMatches />}
      {activeTab === 'ats_scanner' && <ATSScanner />}
      {activeTab === 'tailor' && <TailorStudio />}
      {activeTab === 'outreach' && <OutreachQueue />}
      {activeTab === 'tracker' && <Tracker />}
      {activeTab === 'toolkit' && <CareerToolkit />}
      {activeTab === 'analytics' && <Analytics />}
    </div>
  );
};

const RootGate: React.FC = () => {
  const { isAuthenticated } = useApp();
  if (!isAuthenticated) return <LoginGate />;
  return (
    <Layout>
      <ActiveScreen />
    </Layout>
  );
};

export const App: React.FC = () => (
  <AppProvider>
    <RootGate />
  </AppProvider>
);

export default App;
