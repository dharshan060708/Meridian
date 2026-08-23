'use client'

import React, { Suspense, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter, useSearchParams } from 'next/navigation'
import { Check, CheckCircle2, Eye, EyeOff, KeyRound, Lock, X } from 'lucide-react'
import { Button } from '../../../components/ui/Button'
import { Alert } from '../../../components/ui/Alert'

function ResetPasswordForm() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const token = searchParams.get('token')

  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSuccess, setIsSuccess] = useState(false)

  // Password requirements
  const passwordRequirements = useMemo(() => {
    return [
      { label: 'At least 8 characters', met: password.length >= 8 },
      { label: 'Contains a number or symbol', met: /[0-9!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?]/.test(password) },
      { label: 'Contains uppercase letter', met: /[A-Z]/.test(password) },
    ]
  }, [password])

  const isPasswordValid = passwordRequirements.every((r) => r.met)
  const doPasswordsMatch = password.length > 0 && password === confirmPassword

  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!token) {
      setErrorMessage('Reset token is missing from the URL. Please request a new reset link.')
      return
    }

    if (!isPasswordValid) {
      setErrorMessage('Please satisfy all password security requirements.')
      return
    }

    if (password !== confirmPassword) {
      setErrorMessage('Passwords do not match.')
      return
    }

    setIsLoading(true)
    setErrorMessage(null)

    try {
      const response = await fetch('/api/v1/auth/reset-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, new_password: password }),
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || 'Failed to reset password. The link may have expired.')
      }

      setIsSuccess(true)
      setTimeout(() => {
        router.push('/auth/login')
      }, 3000)
    } catch (err: any) {
      setErrorMessage(err.message || 'Failed to reset password.')
    } finally {
      setIsLoading(false)
    }
  }

  if (!token) {
    return (
      <div className="min-h-screen bg-[#F8FAF9] flex items-center justify-center p-4 sm:p-6">
        <div className="w-full max-w-[420px] bg-white rounded-3xl border border-[#DEE7E1] p-6 sm:p-8 shadow-xs text-center space-y-4">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-red-50 text-red-600">
            <KeyRound className="h-6 w-6" />
          </div>
          <h1 className="text-lg font-bold text-[#111B17]">Invalid Reset Link</h1>
          <p className="text-xs text-[#7A8F85]">
            This password reset link is invalid or missing a security token. Please request a new reset link.
          </p>
          <Link href="/auth/login" className="inline-block w-full">
            <Button size="md" variant="primary" className="w-full">
              Return to Login
            </Button>
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#F8FAF9] flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-[440px] bg-white rounded-3xl border border-[#DEE7E1] p-6 sm:p-8 shadow-xs">
        <div className="flex flex-col items-center text-center mb-6">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-[#3B7D69] to-[#1E4A3D] text-white shadow-sm mb-3">
            <KeyRound className="h-6 w-6 text-[#EAF3EE]" />
          </div>
          <h1 className="text-xl font-bold text-[#111B17]">Set New Password</h1>
          <p className="text-xs text-[#7A8F85] mt-1">Choose a secure new password for your account</p>
        </div>

        {isSuccess ? (
          <div className="py-4 text-center space-y-3">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#E8F5E9] text-[#2E7D32]">
              <CheckCircle2 className="h-7 w-7" />
            </div>
            <h2 className="text-sm font-bold text-[#111B17]">Password Reset Complete</h2>
            <p className="text-xs text-[#4C5F57]">
              Your password has been successfully updated. Redirecting you to the sign-in screen...
            </p>
            <Link href="/auth/login" className="inline-block w-full pt-2">
              <Button size="sm" variant="primary" className="w-full">
                Sign In Now
              </Button>
            </Link>
          </div>
        ) : (
          <>
            {errorMessage && (
              <div className="mb-4" aria-live="polite">
                <Alert variant="warning">{errorMessage}</Alert>
              </div>
            )}

            <form onSubmit={handleResetPassword} className="space-y-4">
              <div>
                <label htmlFor="reset-password" className="block text-xs font-semibold text-[#111B17] mb-1.5">
                  New Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
                  <input
                    id="reset-password"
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

                {/* Password strength checklist */}
                {password.length > 0 && (
                  <div className="mt-2 space-y-1 p-2.5 rounded-xl bg-[#F9FAF9] border border-[#E8ECE9]">
                    <p className="text-[10px] font-semibold text-[#7A8F85] uppercase tracking-wider mb-1">
                      Password Requirements
                    </p>
                    {passwordRequirements.map((req, idx) => (
                      <div key={idx} className="flex items-center gap-1.5 text-[11px]">
                        {req.met ? (
                          <Check className="h-3.5 w-3.5 text-green-600 shrink-0" />
                        ) : (
                          <X className="h-3.5 w-3.5 text-[#9B9B9B] shrink-0" />
                        )}
                        <span className={req.met ? 'text-green-800' : 'text-[#7A8F85]'}>
                          {req.label}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <label htmlFor="reset-confirm-password" className="block text-xs font-semibold text-[#111B17] mb-1.5">
                  Confirm New Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
                  <input
                    id="reset-confirm-password"
                    type={showConfirmPassword ? 'text' : 'password'}
                    required
                    disabled={isLoading}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] py-2 pl-9 pr-9 text-xs text-[#111B17] outline-none focus:border-[#1B4332] disabled:opacity-60"
                  />
                  <button
                    type="button"
                    disabled={isLoading}
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="absolute right-3 top-2.5 text-[#9B9B9B] hover:text-[#111B17]"
                    aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                  >
                    {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
                {confirmPassword.length > 0 && (
                  <p className={`text-[11px] mt-1 ${doPasswordsMatch ? 'text-green-700' : 'text-red-600'}`}>
                    {doPasswordsMatch ? '✓ Passwords match' : '✗ Passwords do not match'}
                  </p>
                )}
              </div>

              <Button
                size="md"
                variant="primary"
                type="submit"
                isLoading={isLoading}
                disabled={isLoading || (password.length > 0 && !isPasswordValid)}
                className="w-full mt-2"
              >
                Save New Password
              </Button>
            </form>
          </>
        )}

        <div className="mt-6 pt-4 border-t border-[#F0F0F0] text-center text-xs text-[#7A8F85]">
          Remember your password?{' '}
          <Link href="/auth/login" className="font-semibold text-[#1B4332] hover:underline">
            Back to Sign In
          </Link>
        </div>
      </div>
    </div>
  )
}

export default function ResetPasswordPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#F8FAF9] flex items-center justify-center p-4">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-[#1B4332] border-t-transparent" />
        </div>
      }
    >
      <ResetPasswordForm />
    </Suspense>
  )
}
