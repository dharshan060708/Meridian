'use client'

import React, { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { CheckCircle2, Eye, EyeOff, Lock, Mail } from 'lucide-react'
import { Button } from '../../../components/ui/Button'
import { Alert } from '../../../components/ui/Alert'
import { Modal } from '../../../components/ui/Modal'
import { getCurrentUser } from '../../../services/chatService'

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  // Forgot password modal state
  const [isForgotModalOpen, setIsForgotModalOpen] = useState(false)
  const [forgotEmail, setForgotEmail] = useState('')
  const [forgotLoading, setForgotLoading] = useState(false)
  const [forgotSuccess, setForgotSuccess] = useState(false)

  // Redirect if already authenticated
  useEffect(() => {
    getCurrentUser().then((user) => {
      if (user) {
        router.push('/')
      }
    })
  }, [router])

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)
    setErrorMessage(null)

    try {
      const response = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ email, password }),
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || 'Invalid email or password.')
      }

      router.push('/')
    } catch (err: any) {
      setErrorMessage(err.message || 'Login failed. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleForgotPassword = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!forgotEmail) return
    setForgotLoading(true)

    try {
      await fetch('/api/v1/auth/forgot-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: forgotEmail }),
      })
      setForgotSuccess(true)
    } catch {
      setForgotSuccess(true)
    } finally {
      setForgotLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#F8FAF9] flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-[420px] bg-white rounded-3xl border border-[#DEE7E1] p-6 sm:p-8 shadow-xs">
        {/* Brand Header */}
        <div className="flex flex-col items-center text-center mb-6">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-[#3B7D69] to-[#1E4A3D] text-white shadow-sm mb-3">
            <svg className="h-6 w-6" viewBox="0 0 24 24" fill="none" stroke="#EAF3EE" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 12h4l2-7 4 14 2-7h6"/>
            </svg>
          </div>
          <h1 className="text-xl font-bold text-[#111B17]">Welcome to Meridian</h1>
          <p className="text-xs text-[#7A8F85] mt-1">Sign in to your clinical AI healthcare assistant</p>
        </div>

        {errorMessage && (
          <div className="mb-4" aria-live="polite">
            <Alert variant="warning">{errorMessage}</Alert>
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label htmlFor="login-email" className="block text-xs font-semibold text-[#111B17] mb-1.5">
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
              <input
                id="login-email"
                type="email"
                required
                disabled={isLoading}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
                className="w-full rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] py-2 pl-9 pr-3 text-xs text-[#111B17] outline-none focus:border-[#1B4332] disabled:opacity-60"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label htmlFor="login-password" className="block text-xs font-semibold text-[#111B17]">
                Password
              </label>
              <button
                type="button"
                onClick={() => {
                  setForgotEmail(email)
                  setForgotSuccess(false)
                  setIsForgotModalOpen(true)
                }}
                className="text-[11px] font-medium text-[#1B4332] hover:underline"
              >
                Forgot password?
              </button>
            </div>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
              <input
                id="login-password"
                type={showPassword ? 'text' : 'password'}
                required
                disabled={isLoading}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] py-2 pl-9 pr-9 text-xs text-[#111B17] outline-none focus:border-[#1B4332] disabled:opacity-60"
              />
              <button
                type="button"
                disabled={isLoading}
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-2.5 text-[#9B9B9B] hover:text-[#111B17]"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <Button size="md" variant="primary" type="submit" isLoading={isLoading} disabled={isLoading} className="w-full mt-2">
            Sign In
          </Button>
        </form>

        <div className="mt-6 pt-4 border-t border-[#F0F0F0] text-center text-xs text-[#7A8F85]">
          Don&apos;t have an account?{' '}
          <Link href="/auth/register" className="font-semibold text-[#1B4332] hover:underline">
            Register here
          </Link>
        </div>
      </div>

      {/* Forgot Password Modal */}
      <Modal
        isOpen={isForgotModalOpen}
        onClose={() => setIsForgotModalOpen(false)}
        title="Reset Your Password"
        description="Enter your registered email address to receive password reset instructions."
        maxWidth="sm"
      >
        {forgotSuccess ? (
          <div className="py-4 text-center space-y-3">
            <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-full bg-[#E8F5E9] text-[#2E7D32]">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <p className="text-xs text-[#4C5F57]">
              If an account is associated with <strong>{forgotEmail}</strong>, we have dispatched instructions to reset your password.
            </p>
            <Button size="sm" variant="primary" onClick={() => setIsForgotModalOpen(false)}>
              Back to Login
            </Button>
          </div>
        ) : (
          <form onSubmit={handleForgotPassword} className="space-y-4 mt-2">
            <div>
              <label htmlFor="forgot-email" className="block text-xs font-semibold text-[#111B17] mb-1">
                Email Address
              </label>
              <input
                id="forgot-email"
                type="email"
                required
                value={forgotEmail}
                onChange={(e) => setForgotEmail(e.target.value)}
                placeholder="name@example.com"
                className="w-full rounded-xl border border-[#DEE7E1] px-3 py-2 text-xs text-[#111B17] outline-none focus:border-[#1B4332]"
              />
            </div>
            <div className="flex items-center justify-end gap-2 pt-2">
              <Button size="sm" variant="ghost" onClick={() => setIsForgotModalOpen(false)}>
                Cancel
              </Button>
              <Button size="sm" variant="primary" type="submit" isLoading={forgotLoading}>
                Send Reset Link
              </Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
