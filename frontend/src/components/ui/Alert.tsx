import React from 'react'
import { AlertCircle, AlertTriangle, CheckCircle2, Info } from 'lucide-react'

export interface AlertProps {
  variant?: 'info' | 'warning' | 'emergency' | 'success'
  title?: string
  children: React.ReactNode
  className?: string
  action?: React.ReactNode
}

export const Alert: React.FC<AlertProps> = ({
  variant = 'info',
  title,
  children,
  className = '',
  action,
}) => {
  const styles = {
    info: {
      container: 'bg-[#F0F5F2] border-[#D5E2DB] text-[#1B4332]',
      icon: <Info className="h-4 w-4 text-[#1B4332] shrink-0 mt-0.5" />,
      titleColor: 'text-[#1B4332]',
    },
    warning: {
      container: 'bg-[#FFF8E1] border-[#FFE082] text-[#8D6E63]',
      icon: <AlertTriangle className="h-4 w-4 text-[#E65100] shrink-0 mt-0.5" />,
      titleColor: 'text-[#E65100]',
    },
    emergency: {
      container: 'bg-[#FFEBEE] border-[#FFCDD2] text-[#B71C1C]',
      icon: <AlertCircle className="h-4 w-4 text-[#C62828] shrink-0 mt-0.5" />,
      titleColor: 'text-[#C62828]',
    },
    success: {
      container: 'bg-[#E8F5E9] border-[#C8E6C9] text-[#2E7D32]',
      icon: <CheckCircle2 className="h-4 w-4 text-[#2E7D32] shrink-0 mt-0.5" />,
      titleColor: 'text-[#2E7D32]',
    },
  }

  const current = styles[variant]

  return (
    <div className={`p-4 rounded-2xl border ${current.container} ${className}`} role="alert">
      <div className="flex items-start gap-3">
        {current.icon}
        <div className="flex-1">
          {title && <p className={`font-semibold text-xs uppercase tracking-wider ${current.titleColor}`}>{title}</p>}
          <div className="text-[13px] leading-relaxed mt-0.5">{children}</div>
          {action && <div className="mt-3">{action}</div>}
        </div>
      </div>
    </div>
  )
}
