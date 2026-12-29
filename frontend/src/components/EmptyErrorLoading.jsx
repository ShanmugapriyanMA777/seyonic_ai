import React from 'react';
import { AlertCircle, Inbox, Loader2 } from 'lucide-react';

export function LoadingState({ label = 'Loading telemetry...' }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-[#1E2D44] bg-[#111B2B] p-10 text-center">
      <Loader2 className="mb-3 h-7 w-7 animate-spin text-[#7C83FF]" />
      <p className="text-sm font-medium text-[#F8FAFC]">{label}</p>
      <p className="mt-1 text-xs text-[#94A3B8]">Read-only verification in progress</p>
    </div>
  );
}

export function EmptyState({ title = 'No data available', description = 'Run an investigation or select an incident.', action = null }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-[#1E2D44] bg-[#0D1422] p-10 text-center">
      <Inbox className="mb-3 h-8 w-8 text-[#94A3B8]" />
      <p className="text-sm font-semibold text-[#F8FAFC]">{title}</p>
      <p className="mt-1 max-w-md text-xs text-[#94A3B8]">{description}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function ErrorState({ message = 'Unable to load resource.', onRetry = null }) {
  return (
    <div className="flex items-start justify-between gap-4 rounded-lg border border-[#EF4444]/40 bg-[#EF4444]/10 p-4">
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#EF4444]" />
        <div>
          <p className="text-sm font-semibold text-[#F8FAFC]">Operation Error</p>
          <p className="mt-0.5 text-xs text-[#F8FAFC]/80">{message}</p>
        </div>
      </div>
      {onRetry ? (
        <button
          onClick={onRetry}
          className="rounded border border-[#EF4444]/40 bg-[#111B2B] px-3 py-1.5 text-xs font-medium text-[#F8FAFC] hover:bg-[#172337]"
        >
          Retry
        </button>
      ) : null}
    </div>
  );
}
