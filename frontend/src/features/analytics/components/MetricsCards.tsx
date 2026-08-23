import React from 'react'

export interface MetricCardItem {
  label: string
  value: string | number
  delta?: string
  icon?: React.ReactNode
  variant?: 'default' | 'success' | 'warning' | 'emergency'
}

interface MetricsCardsProps {
  metrics: MetricCardItem[]
}

export default function MetricsCards({ metrics }: MetricsCardsProps) {
  const variantStyles = {
    default: 'bg-white border-[#DEE7E1] text-[#111B17]',
    success: 'bg-white border-[#C8E6C9] text-[#2E7D32]',
    warning: 'bg-white border-[#FFE082] text-[#E65100]',
    emergency: 'bg-white border-[#FFCDD2] text-[#C62828]',
  }

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {metrics.map((metric) => {
        const variant = metric.variant || 'default'
        return (
          <article
            key={metric.label}
            className={`rounded-2xl border p-4 shadow-xs flex flex-col justify-between ${variantStyles[variant]}`}
          >
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-[#7A8F85]">{metric.label}</p>
              {metric.icon && <span className="text-[#3D6B5E]">{metric.icon}</span>}
            </div>
            <div className="mt-3">
              <p className="text-2xl font-bold text-[#111B17] tracking-tight">{metric.value}</p>
              {metric.delta && (
                <p className="mt-1 text-[11px] font-medium text-[#2E7D32]">{metric.delta}</p>
              )}
            </div>
          </article>
        )
      })}
    </div>
  )
}
