import React, { useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { seyonicApi } from './api/client';
import { Layout } from './components/Layout';
import { AuthProvider } from './context/AuthContext';
import { AgentMonitor } from './pages/AgentMonitor';
import { ApprovalCenter } from './pages/ApprovalCenter';
import { AuditCenter } from './pages/AuditCenter';
import { CommandCenter } from './pages/CommandCenter';
import { EvidenceDnaGraph } from './pages/EvidenceDnaGraph';
import { FailurePropagationMap } from './pages/FailurePropagationMap';
import { HypothesisTournament } from './pages/HypothesisTournament';
import { IncidentIntake } from './pages/IncidentIntake';
import { IncidentTimeMachine } from './pages/IncidentTimeMachine';
import { InvestigationWorkspace } from './pages/InvestigationWorkspace';
import { RemediationAdvisor } from './pages/RemediationAdvisor';
import { RootCauseAnalysis } from './pages/RootCauseAnalysis';
import { SettingsPage } from './pages/SettingsPage';

export default function App() {
  const [incidents, setIncidents] = useState([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState('');
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  const refreshIncidents = async (preferredId = null) => {
    try {
      const list = await seyonicApi.listIncidents();
      setIncidents(list);
      if (preferredId) {
        setSelectedIncidentId(preferredId);
      } else if (!selectedIncidentId && list.length > 0) {
        setSelectedIncidentId(list[0].id);
      }
      setRefreshTrigger((n) => n + 1);
    } catch {
      // handled per page
    }
  };

  useEffect(() => {
    refreshIncidents();
  }, []);

  return (
    <AuthProvider>
      <BrowserRouter>
        <Layout
          incidents={incidents}
          selectedIncidentId={selectedIncidentId}
          onSelectIncident={setSelectedIncidentId}
        >
          <Routes>
            <Route
              path="/"
              element={
                <CommandCenter
                  onSelectIncident={(id) => refreshIncidents(id)}
                  refreshTrigger={refreshTrigger}
                />
              }
            />
            <Route
              path="/intake"
              element={<IncidentIntake onIncidentReady={(id) => refreshIncidents(id)} />}
            />
            <Route
              path="/workspace"
              element={
                <InvestigationWorkspace
                  incidentId={selectedIncidentId}
                  onRefresh={() => refreshIncidents(selectedIncidentId)}
                />
              }
            />
            <Route
              path="/time-machine"
              element={<IncidentTimeMachine incidentId={selectedIncidentId} />}
            />
            <Route
              path="/evidence-dna"
              element={<EvidenceDnaGraph incidentId={selectedIncidentId} />}
            />
            <Route
              path="/hypotheses"
              element={<HypothesisTournament incidentId={selectedIncidentId} />}
            />
            <Route
              path="/propagation"
              element={<FailurePropagationMap incidentId={selectedIncidentId} />}
            />
            <Route
              path="/root-cause"
              element={<RootCauseAnalysis incidentId={selectedIncidentId} />}
            />
            <Route
              path="/remediation"
              element={<RemediationAdvisor incidentId={selectedIncidentId} />}
            />
            <Route
              path="/approvals"
              element={<ApprovalCenter onRefresh={() => refreshIncidents(selectedIncidentId)} />}
            />
            <Route path="/audit" element={<AuditCenter />} />
            <Route
              path="/agents"
              element={<AgentMonitor incidentId={selectedIncidentId} />}
            />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AuthProvider>
  );
}
