import React from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Clock,
  HelpCircle,
  Info,
  ShieldAlert,
  XCircle,
} from 'lucide-react';

const STATUS_MAP = {
  CRITICAL: { color: 'text-[#EF4444] bg-[#EF4444]/10 border-[#EF4444]/30', Icon: AlertOctagon },
  HIGH: { color: 'text-[#F97316] bg-[#F97316]/10 border-[#F97316]/30', Icon: AlertTriangle },
  SUSPECTED_ORIGIN: { color: 'text-[#F97316] bg-[#F97316]/10 border-[#F97316]/30', Icon: AlertTriangle },
  CONFIRMED: { color: 'text-[#EF4444] bg-[#EF4444]/10 border-[#EF4444]/30', Icon: AlertOctagon },
  IMPACTED: { color: 'text-[#FACC15] bg-[#FACC15]/10 border-[#FACC15]/30', Icon: AlertTriangle },
  MEDIUM: { color: 'text-[#FACC15] bg-[#FACC15]/10 border-[#FACC15]/30', Icon: AlertTriangle },
  WARNING: { color: 'text-[#FACC15] bg-[#FACC15]/10 border-[#FACC15]/30', Icon: AlertTriangle },
  LOW: { color: 'text-[#38BDF8] bg-[#38BDF8]/10 border-[#38BDF8]/30', Icon: Info },
  INFO: { color: 'text-[#38BDF8] bg-[#38BDF8]/10 border-[#38BDF8]/30', Icon: Info },
  HEALTHY: { color: 'text-[#22C55E] bg-[#22C55E]/10 border-[#22C55E]/30', Icon: CheckCircle2 },
  APPROVED: { color: 'text-[#22C55E] bg-[#22C55E]/10 border-[#22C55E]/30', Icon: CheckCircle2 },
  SUPPORTED: { color: 'text-[#22C55E] bg-[#22C55E]/10 border-[#22C55E]/30', Icon: CheckCircle2 },
  COMPLETED: { color: 'text-[#22C55E] bg-[#22C55E]/10 border-[#22C55E]/30', Icon: CheckCircle2 },
  PENDING_HUMAN_APPROVAL: { color: 'text-[#7C83FF] bg-[#7C83FF]/10 border-[#7C83FF]/30', Icon: Clock },
  INVESTIGATING: { color: 'text-[#38BDF8] bg-[#38BDF8]/10 border-[#38BDF8]/30', Icon: Clock },
  RUNNING: { color: 'text-[#38BDF8] bg-[#38BDF8]/10 border-[#38BDF8]/30', Icon: Clock },
  LOOPED: { color: 'text-[#FACC15] bg-[#FACC15]/10 border-[#FACC15]/30', Icon: Clock },
  REJECTED: { color: 'text-[#EF4444] bg-[#EF4444]/10 border-[#EF4444]/30', Icon: XCircle },
  CONTRADICTED: { color: 'text-[#EF4444] bg-[#EF4444]/10 border-[#EF4444]/30', Icon: XCircle },
  FAILED: { color: 'text-[#EF4444] bg-[#EF4444]/10 border-[#EF4444]/30', Icon: XCircle },
  MORE_EVIDENCE_REQUIRED: { color: 'text-[#FACC15] bg-[#FACC15]/10 border-[#FACC15]/30', Icon: ShieldAlert },
  INCONCLUSIVE: { color: 'text-[#FACC15] bg-[#FACC15]/10 border-[#FACC15]/30', Icon: HelpCircle },
  INSUFFICIENT_EVIDENCE: { color: 'text-[#FACC15] bg-[#FACC15]/10 border-[#FACC15]/30', Icon: HelpCircle },
  FALSE_POSITIVE: { color: 'text-[#94A3B8] bg-[#94A3B8]/10 border-[#94A3B8]/30', Icon: CheckCircle2 },
  UNKNOWN: { color: 'text-[#94A3B8] bg-[#64748B]/15 border-[#64748B]/40', Icon: HelpCircle },
  SKIPPED: { color: 'text-[#94A3B8] bg-[#64748B]/15 border-[#64748B]/40', Icon: HelpCircle },
  IDLE: { color: 'text-[#94A3B8] bg-[#64748B]/15 border-[#64748B]/40', Icon: Clock },
  OPEN: { color: 'text-[#38BDF8] bg-[#38BDF8]/10 border-[#38BDF8]/30', Icon: Info },
};

export function StatusBadge({ value, className = '' }) {
  const key = String(value || 'UNKNOWN').toUpperCase();
  const cfg = STATUS_MAP[key] || STATUS_MAP.UNKNOWN;
  const Icon = cfg.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-medium tracking-wide ${cfg.color} ${className}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" />
      <span>{key.replaceAll('_', ' ')}</span>
    </span>
  );
}
