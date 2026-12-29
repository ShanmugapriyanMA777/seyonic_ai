import React from 'react';
import { AlertTriangle, Cpu, Hash, ShieldAlert, X } from 'lucide-react';
import { StatusBadge } from './StatusBadge';

export function EvidenceDrawer({ evidence, onClose }) {
  if (!evidence) return null;

  return (
    <div className="fixed inset-y-0 right-0 z-40 flex w-full max-w-lg flex-col border-l border-[#1E2D44] bg-[#0D1422] shadow-2xl">
      <div className="flex h-16 items-center justify-between border-b border-[#1E2D44] px-5">
        <div>
          <div className="font-mono text-xs text-[#7C83FF]">{evidence.id}</div>
          <div className="text-sm font-semibold text-[#F8FAFC]">{evidence.source}</div>
        </div>
        <button
          onClick={onClose}
          className="rounded p-1.5 text-[#94A3B8] hover:bg-[#172337] hover:text-[#F8FAFC]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
        <div className="flex flex-wrap gap-2">
          <StatusBadge value={evidence.trust_level} />
          {evidence.is_synthetic && (
            <span className="inline-flex items-center gap-1 rounded border border-[#FACC15]/30 bg-[#FACC15]/10 px-2 py-0.5 font-mono text-[11px] text-[#FACC15]">
              <Cpu className="h-3 w-3" /> SYNTHETIC
            </span>
          )}
          {evidence.injection_detected && (
            <span className="inline-flex items-center gap-1 rounded border border-[#EF4444]/40 bg-[#EF4444]/10 px-2 py-0.5 font-mono text-[11px] text-[#EF4444]">
              <ShieldAlert className="h-3 w-3" /> INJECTION NEUTRALIZED
            </span>
          )}
        </div>

        <div className="grid grid-cols-2 gap-3 rounded-lg border border-[#1E2D44] bg-[#111B2B] p-3">
          <div>
            <div className="text-[#94A3B8]">Retrieval Method</div>
            <div className="mt-0.5 font-mono text-[#F8FAFC]">{evidence.method}</div>
          </div>
          <div>
            <div className="text-[#94A3B8]">Event Timestamp</div>
            <div className="mt-0.5 font-mono text-[#F8FAFC]">{evidence.event_time}</div>
          </div>
          <div className="col-span-2">
            <div className="flex items-center gap-1 text-[#94A3B8]">
              <Hash className="h-3 w-3" /> SHA-256 Content Hash
            </div>
            <div className="mt-0.5 break-all font-mono text-[11px] text-[#94A3B8]">
              {evidence.content_hash}
            </div>
          </div>
        </div>

        {evidence.injection_detected && (
          <div className="rounded-lg border border-[#EF4444]/40 bg-[#EF4444]/10 p-3 text-[#F8FAFC]">
            <div className="flex items-center gap-1.5 font-semibold text-[#EF4444]">
              <AlertTriangle className="h-4 w-4" /> Untrusted Injection Attempt Flagged
            </div>
            <p className="mt-1 text-[#94A3B8]">
              Detected directives ({(evidence.injection_flags || []).join(', ')}) were neutralized and treated strictly as data.
            </p>
          </div>
        )}

        <div>
          <div className="mb-1.5 font-medium text-[#94A3B8]">Sanitized Redacted Content</div>
          <pre className="whitespace-pre-wrap rounded-lg border border-[#1E2D44] bg-[#080D18] p-3.5 font-mono text-[11px] leading-relaxed text-[#F8FAFC]">
            {evidence.content}
          </pre>
        </div>
      </div>
    </div>
  );
}
