import { AlertCircle, CheckCircle2, Clock, Loader2 } from 'lucide-react'

const STATUS_STYLES = {
  Completed: {
    wrapper: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    Icon: CheckCircle2,
    spin: false,
  },
  Processing: {
    wrapper: 'bg-sky-50 text-sky-700 border-sky-200',
    Icon: Loader2,
    spin: true,
  },
  Pending: {
    wrapper: 'bg-amber-50 text-amber-700 border-amber-200',
    Icon: Clock,
    spin: false,
  },
  Failed: {
    wrapper: 'bg-rose-50 text-rose-700 border-rose-200',
    Icon: AlertCircle,
    spin: false,
  },
}

export default function StatusBadge({ status }) {
  const config = STATUS_STYLES[status] || STATUS_STYLES.Pending
  const { wrapper, Icon, spin } = config

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${wrapper}`}
    >
      <Icon className={`w-3.5 h-3.5 ${spin ? 'animate-spin' : ''}`} />
      {status}
    </span>
  )
}
