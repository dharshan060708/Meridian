'use client'

import React, { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Check, Eye, EyeOff, Lock, Mail, ShieldCheck, User, X } from 'lucide-react'
import { Button } from '../../../components/ui/Button'
import { Alert } from '../../../components/ui/Alert'
import { getCurrentUser } from '../../../services/chatService'

export default function RegisterPage() {
  const router = useRouter()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  // Redirect if already authenticated
  useEffect(() => {
    getCurrentUser().then((user) => {
      if (user) {
        router.push('/')
      }
    })
  }, [router])

  // Password strength checks
  const passwordRequirements = useMemo(() => {
    return [
      { label: 'At least 8 characters', met: password.length >= 8 },
      { label: 'Contains a number or symbol', met: /[0-9!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?]/.test(password) },
      { label: 'Contains uppercase letter', met: /[A-Z]/.test(password) },
    ]
  }, [password])

  const isPasswordValid = passwordRequirements.every((r) => r.met)
  const doPasswordsMatch = password.length > 0 && password === confirmPassword

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()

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
      const response = await fetch('/api/v1/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ email, password, full_name: fullName }),
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || 'Registration failed.')
      }

      router.push('/')
    } catch (err: any) {
      setErrorMessage(err.message || 'Registration failed. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#F8FAF9] flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-[440px] bg-white rounded-3xl border border-[#DEE7E1] p-6 sm:p-8 shadow-xs">
        <div className="flex flex-col items-center text-center mb-6">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-[#3B7D69] to-[#1E4A3D] text-white shadow-sm mb-3">
            <svg className="h-6 w-6" viewBox="0 0 24 24" fill="none" stroke="#EAF3EE" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 12h4l2-7 4 14 2-7h6"/>
            </svg>
          </div>
          <h1 className="text-xl font-bold text-[#111B17]">Create Your Account</h1>
          <p className="text-xs text-[#7A8F85] mt-1">Get started with Meridian Health Assistant</p>
        </div>

        {errorMessage && (
          <div className="mb-4" aria-live="polite">
            <Alert variant="warning">{errorMessage}</Alert>
          </div>
        )}

        <form onSubmit={handleRegister} className="space-y-4">
          <div>
            <label htmlFor="register-name" className="block text-xs font-semibold text-[#111B17] mb-1.5">
              Full Name
            </label>
            <div className="relative">
              <User className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
              <input
                id="register-name"
                type="text"
                required
                disabled={isLoading}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Asha Nair"
                className="w-full rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] py-2 pl-9 pr-3 text-xs text-[#111B17] outline-none focus:border-[#1B4332] disabled:opacity-60"
              />
            </div>
          </div>

          <div>
            <label htmlFor="register-email" className="block text-xs font-semibold text-[#111B17] mb-1.5">
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
              <input
                id="register-email"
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
            <label htmlFor="register-password" className="block text-xs font-semibold text-[#111B17] mb-1.5">
              Password
            </label>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
              <input
                id="register-password"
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
                  Password Strength Requirements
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
            <label htmlFor="register-confirm-password" className="block text-xs font-semibold text-[#111B17] mb-1.5">
              Confirm Password
            </label>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#9B9B9B]" />
              <input
                id="register-confirm-password"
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
            Create Account
          </Button>
        </form>

        <div className="mt-6 pt-4 border-t border-[#F0F0F0] text-center text-xs text-[#7A8F85]">
          Already have an account?{' '}
          <Link href="/auth/login" className="font-semibold text-[#1B4332] hover:underline">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  )
}
