import React from 'react'

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'success' | 'warning' | 'emergency' | 'neutral'
  size?: 'sm' | 'md'
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  size = 'md',
  className = '',
  ...props
}) => {
  const baseStyles = 'inline-flex items-center font-medium rounded-full tracking-wide'

  const variantStyles = {
    default: 'bg-[#E8EDEA] text-[#1B4332]',
    success: 'bg-[#E8F5E9] text-[#2E7D32]',
    warning: 'bg-[#FFF3E0] text-[#E65100]',
    emergency: 'bg-[#FFEBEE] text-[#C62828]',
    neutral: 'bg-[#F0F1F0] text-[#4A4A4A]',
  }

  const sizeStyles = {
    sm: 'text-[10px] px-2 py-0.5',
    md: 'text-[11.5px] px-2.5 py-1',
  }

  return (
    <span className={`${baseStyles} ${variantStyles[variant]} ${sizeStyles[size]} ${className}`} {...props}>
      {children}
    </span>
  )
}
