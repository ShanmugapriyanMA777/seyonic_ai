import React, { useEffect, useState } from 'react';
import { Cpu, Database, Lock, ShieldCheck } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

export function SettingsPage() {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    seyonicApi
      .getSettingsStatus()
      .then(setSettings)
      .catch((e) => setError(e?.response?.data?.detail || e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState label="Inspecting runtime configuration..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-[#F8FAFC]">Settings & Runtime Status</h1>
        <p className="mt-0.5 text-xs text-[#94A3B8]">
          Model engine, read-only connectors, database backend, and safety configuration (all secrets excluded).
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5 space-y-3 text-xs">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#F8FAFC]">
            <Cpu className="h-4 w-4 text-[#7C83FF]" /> Model & Reasoning Engine
          </div>
          <div className="flex justify-between rounded border border-[#1E2D44] bg-[#0D1422] p-3">
            <span className="text-[#94A3B8]">Active Mode</span>
            <span className="font-mono text-[#22C55E]">{settings?.model?.provider_status}</span>
          </div>
          <div className="flex justify-between rounded border border-[#1E2D44] bg-[#0D1422] p-3">
            <span className="text-[#94A3B8]">Deterministic Zero-Key Mode</span>
            <span className="font-mono text-[#F8FAFC]">
              {String(settings?.model?.deterministic_demo_ready)}
            </span>
          </div>
        </div>

        <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5 space-y-3 text-xs">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#F8FAFC]">
            <Database className="h-4 w-4 text-[#38BDF8]" /> Database & Migrations
          </div>
          <div className="flex justify-between rounded border border-[#1E2D44] bg-[#0D1422] p-3">
            <span className="text-[#94A3B8]">Database Backend</span>
            <span className="font-mono text-[#F8FAFC]">{settings?.database?.backend}</span>
          </div>
          <div className="flex justify-between rounded border border-[#1E2D44] bg-[#0D1422] p-3">
            <span className="text-[#94A3B8]">Connection Status</span>
            <StatusBadge value={settings?.database?.connected ? 'HEALTHY' : 'CRITICAL'} />
          </div>
        </div>
      </div>

      <div className="rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#F8FAFC]">
          <ShieldCheck className="h-4 w-4 text-[#22C55E]" /> Connectors & Safety Policy
        </div>
        <div className="mt-3 space-y-2 text-xs">
          {(settings?.connectors || []).map((c) => (
            <div
              key={c.name}
              className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#1E2D44] bg-[#0D1422] px-4 py-2.5"
            >
              <div>
                <div className="font-medium text-[#F8FAFC]">{c.name}</div>
                <div className="font-mono text-[11px] text-[#94A3B8]">{c.mode}</div>
              </div>
              <div className="flex items-center gap-3">
                <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#94A3B8]">
                  <Lock className="h-3 w-3 text-[#22C55E]" /> write_capable: {String(c.write_capable)}
                </span>
                <StatusBadge
                  value={
                    c.status.includes('ACTIVE')
                      ? 'HEALTHY'
                      : c.status === 'PROHIBITED_BY_POLICY'
                      ? 'CRITICAL'
                      : 'UNKNOWN'
                  }
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
