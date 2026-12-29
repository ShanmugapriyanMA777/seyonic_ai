import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, FileJson, Play, PlusCircle, Upload } from 'lucide-react';
import { seyonicApi } from '../api/client';
import { ErrorState, LoadingState } from '../components/EmptyErrorLoading';
import { StatusBadge } from '../components/StatusBadge';

export function IncidentIntake({ onIncidentReady }) {
  const navigate = useNavigate();
  const [scenarios, setScenarios] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [runningScenarioId, setRunningScenarioId] = useState('');
  const [error, setError] = useState('');

  const [title, setTitle] = useState('');
  const [component, setComponent] = useState('revenue_attribution_etl');
  const [severity, setSeverity] = useState('HIGH');
  const [description, setDescription] = useState('');
  const [jsonText, setJsonText] = useState('');
  const [jsonValid, setJsonValid] = useState(null);

  useEffect(() => {
    seyonicApi
      .listScenarios()
      .then(setScenarios)
      .catch((e) => setError(e?.message || 'Failed to load scenarios'))
      .finally(() => setLoading(false));
  }, []);

  const handleJsonChange = (val) => {
    setJsonText(val);
    if (!val.trim()) {
      setJsonValid(null);
      return;
    }
    try {
      const parsed = JSON.parse(val);
      setJsonValid({ ok: true, summary: `Valid JSON (${Object.keys(parsed).length} top-level keys)` });
    } catch (e) {
      setJsonValid({ ok: false, summary: e.message });
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    handleJsonChange(text);
  };

  const handleSubmitForm = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      let telemetryOverride = null;
      if (jsonText.trim()) {
        telemetryOverride = JSON.parse(jsonText);
      }
      const inc = await seyonicApi.createIncident({
        title: title || `${component}: Incident intake`,
        description: description || title || 'Manual incident intake',
        severity,
        component,
        is_synthetic: true,
        telemetry_override: telemetryOverride,
        auto_investigate: true,
      });
      onIncidentReady(inc.id);
      navigate('/workspace');
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Submission failed');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRunScenario = async (id) => {
    setRunningScenarioId(id);
    setError('');
    try {
      const res = await seyonicApi.runScenario(id);
      const incId = res?.incident?.id || res?.incident_id;
      if (incId) {
        onIncidentReady(incId);
        navigate('/workspace');
      }
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Scenario execution failed');
    } finally {
      setRunningScenarioId('');
    }
  };

  if (loading) return <LoadingState label="Loading synthetic scenarios..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-[#F8FAFC]">Incident Intake</h1>
        <p className="mt-0.5 text-xs text-[#94A3B8]">
          Submit a signal manually, upload raw telemetry JSON, or launch a deterministic synthetic scenario.
        </p>
      </div>

      {error && <ErrorState message={error} />}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Intake Form + JSON Upload */}
        <form
          onSubmit={handleSubmitForm}
          className="space-y-4 rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5"
        >
          <div className="flex items-center gap-2 text-sm font-semibold text-[#F8FAFC]">
            <PlusCircle className="h-4 w-4 text-[#7C83FF]" />
            <span>Manual Signal & Telemetry Submission</span>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs text-[#94A3B8]">Target Component</label>
              <input
                required
                value={component}
                onChange={(e) => setComponent(e.target.value)}
                className="mt-1 w-full rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2 font-mono text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs text-[#94A3B8]">Severity Hint</label>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="mt-1 w-full rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2 text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
              >
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs text-[#94A3B8]">Incident Title</label>
            <input
              required
              placeholder="e.g., payments_worker failed with HTTP 429 rate limit exceeded"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 w-full rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2 text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs text-[#94A3B8]">Signal / Error Summary</label>
            <textarea
              rows={3}
              required
              placeholder="Describe the observed failure signal or paste log line (secrets auto-redacted)."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="mt-1 w-full rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2 text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
            />
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label className="flex items-center gap-1.5 text-xs text-[#94A3B8]">
                <FileJson className="h-3.5 w-3.5 text-[#7C83FF]" />
                <span>Optional Raw Telemetry Bundle (JSON)</span>
              </label>
              <label className="inline-flex cursor-pointer items-center gap-1 text-[11px] text-[#7C83FF] hover:underline">
                <Upload className="h-3 w-3" />
                <span>Upload .json</span>
                <input type="file" accept=".json,application/json" onChange={handleFileUpload} className="hidden" />
              </label>
            </div>
            <textarea
              rows={4}
              placeholder='{"pass_1_records": [{"source": "app_logs", "event_time": "2026-12-29T14:22:00Z", "content": "..."}]}'
              value={jsonText}
              onChange={(e) => handleJsonChange(e.target.value)}
              className="mt-1 w-full rounded border border-[#1E2D44] bg-[#080D18] px-3 py-2 font-mono text-[11px] text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
            />
            {jsonValid && (
              <div
                className={`mt-1 flex items-center gap-1.5 text-[11px] ${
                  jsonValid.ok ? 'text-[#22C55E]' : 'text-[#EF4444]'
                }`}
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>{jsonValid.summary}</span>
              </div>
            )}
          </div>

          <button
            type="submit"
            disabled={submitting || (jsonValid && !jsonValid.ok)}
            className="w-full rounded bg-[#7C83FF] px-4 py-2.5 text-xs font-semibold text-[#F8FAFC] hover:bg-[#7C83FF]/90 disabled:opacity-50"
          >
            {submitting ? 'Running 10-Agent Investigation...' : 'Ingest Signal & Investigate (Read-Only)'}
          </button>
        </form>

        {/* Sample Scenarios */}
        <div className="space-y-3 rounded-lg border border-[#1E2D44] bg-[#111B2B] p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#F8FAFC]">
              Synthetic Operational Scenarios ({scenarios.length})
            </h2>
            <span className="font-mono text-[11px] text-[#FACC15]">SYNTHETIC FIXTURES</span>
          </div>
          <div className="max-h-[480px] space-y-2.5 overflow-y-auto pr-1">
            {scenarios.map((scn) => (
              <div
                key={scn.id}
                className="flex items-start justify-between gap-3 rounded-lg border border-[#1E2D44] bg-[#0D1422] p-3 hover:border-[#7C83FF]/40"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[11px] text-[#7C83FF]">{scn.id}</span>
                    {scn.is_primary_demo && (
                      <span className="rounded bg-[#7C83FF]/20 px-1.5 py-0.5 text-[10px] font-medium text-[#7C83FF]">
                        PRIMARY DEMO
                      </span>
                    )}
                    <StatusBadge value={scn.severity_hint} />
                  </div>
                  <div className="text-xs font-semibold text-[#F8FAFC]">{scn.name}</div>
                  <p className="text-[11px] text-[#94A3B8]">{scn.description}</p>
                </div>
                <button
                  onClick={() => handleRunScenario(scn.id)}
                  disabled={runningScenarioId === scn.id}
                  className="inline-flex shrink-0 items-center gap-1 rounded bg-[#172337] px-3 py-1.5 text-xs font-medium text-[#F8FAFC] border border-[#1E2D44] hover:border-[#7C83FF]"
                >
                  <Play className="h-3 w-3 text-[#7C83FF]" />
                  <span>{runningScenarioId === scn.id ? 'Running...' : 'Run'}</span>
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
