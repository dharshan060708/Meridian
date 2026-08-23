'use client'

import React, { useState } from 'react'
import Link from 'next/link'
import {
  AlertTriangle,
  ArrowLeft,
  Camera,
  CheckCircle2,
  FileImage,
  Info,
  Shield,
  Sparkles,
  UploadCloud,
  X,
} from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { Alert } from '../../components/ui/Alert'

interface Observation {
  feature: string
  observation: string
  note: string
}

interface FaceAnalysisResponse {
  face_detected: boolean
  observations: Observation[]
  summary: string
  disclaimer: string
  limitations: string[]
}

export default function FaceAnalysisPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [result, setResult] = useState<FaceAnalysisResponse | null>(null)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isDragOver, setIsDragOver] = useState(false)
  const [consentAgreed, setConsentAgreed] = useState(false)

  const handleFileSelect = (file: File) => {
    if (!file.type.startsWith('image/')) {
      setErrorMessage('Please select a valid image file (JPEG, PNG, WebP).')
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setErrorMessage('Image size exceeds 5MB limit. Please choose a smaller photo.')
      return
    }
    setErrorMessage(null)
    setSelectedFile(file)
    setResult(null)
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    if (e.dataTransfer.files?.[0]) {
      handleFileSelect(e.dataTransfer.files[0])
    }
  }

  const handleAnalyze = async () => {
    if (!selectedFile) return
    setIsUploading(true)
    setErrorMessage(null)

    const formData = new FormData()
    formData.append('file', selectedFile)

    try {
      const response = await fetch('/api/v1/face-analysis', {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || `Analysis failed with status ${response.status}`)
      }

      const data: FaceAnalysisResponse = await response.json()
      setResult(data)
    } catch (err: any) {
      setErrorMessage(err.message || 'An error occurred during facial wellness analysis.')
    } finally {
      setIsUploading(false)
    }
  }

  const handleReset = () => {
    setSelectedFile(null)
    setPreviewUrl(null)
    setResult(null)
    setErrorMessage(null)
  }

  return (
    <div className="min-h-screen bg-[#F8FAF9] text-[#111B17] p-4 sm:p-8">
      <div className="mx-auto max-w-4xl">
        {/* Navigation Header */}
        <div className="flex items-center justify-between pb-6 border-b border-[#DEE7E1]">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-xs font-semibold text-[#1B4332] hover:text-[#163A2B] transition"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Return to Chat</span>
          </Link>
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-0.5 rounded-full bg-[#E8EDEA] text-[#1B4332] text-[11px] font-semibold uppercase tracking-wider">
              Experimental Feature
            </span>
          </div>
        </div>

        {/* Feature Overview */}
        <div className="mt-6">
          <h1 className="text-2xl font-bold text-[#111B17] tracking-tight">
            Wellness Facial Analysis
          </h1>
          <p className="text-xs sm:text-sm text-[#4C5F57] mt-1">
            General wellness observations derived from facial feature geometry and lighting analysis.
          </p>
        </div>

        {/* Strict Medical Disclaimer Notice */}
        <div className="mt-4">
          <Alert variant="warning" title="Important Medical Disclaimer">
            This experimental feature provides <strong>general wellness observations only</strong>. It is <strong>NOT a diagnostic tool</strong> and cannot detect or diagnose any medical illness or condition. Facial analysis is not scientifically validated for clinical diagnoses.
          </Alert>
        </div>

        <div className="mt-6 grid gap-6 md:grid-cols-2">
          {/* Upload Card */}
          <div className="rounded-2xl border border-[#DEE7E1] bg-white p-5 shadow-xs flex flex-col justify-between">
            <div>
              <h2 className="text-sm font-bold text-[#111B17] mb-1">Upload Portrait Photo</h2>
              <p className="text-xs text-[#7A8F85] mb-4">
                Front-facing portrait with even, natural lighting (Max 5MB · JPEG, PNG, WebP).
              </p>

              {!previewUrl ? (
                <div
                  onDragOver={(e) => {
                    e.preventDefault()
                    setIsDragOver(true)
                  }}
                  onDragLeave={() => setIsDragOver(false)}
                  onDrop={handleDrop}
                  className={`border-2 border-dashed rounded-2xl p-8 text-center transition flex flex-col items-center justify-center cursor-pointer ${
                    isDragOver ? 'border-[#1B4332] bg-[#F0F5F2]' : 'border-[#DEE7E1] hover:bg-[#F9FAF9]'
                  }`}
                  onClick={() => document.getElementById('photoUploadInput')?.click()}
                >
                  <UploadCloud className="h-10 w-10 text-[#7A8F85] mb-2" />
                  <p className="text-xs font-semibold text-[#111B17]">Drag & Drop your photo here</p>
                  <p className="text-[11px] text-[#7A8F85] mt-0.5">or click to browse your files</p>
                  <input
                    id="photoUploadInput"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={(e) => e.target.files?.[0] && handleFileSelect(e.target.files[0])}
                  />
                </div>
              ) : (
                <div className="relative rounded-2xl overflow-hidden border border-[#DEE7E1] max-h-64 flex items-center justify-center bg-black/5">
                  <img
                    src={previewUrl}
                    alt="Preview"
                    className="max-h-64 w-auto object-contain"
                  />
                  <button
                    type="button"
                    onClick={handleReset}
                    className="absolute top-2 right-2 rounded-full bg-black/60 p-1.5 text-white hover:bg-black transition"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              )}

              {/* Explicit Biometric & Privacy Consent Checkbox */}
              <div className="mt-4 p-3 rounded-xl bg-[#F0F5F2] border border-[#DEE7E1] text-[11px] text-[#2C4A3E]">
                <label className="flex items-start gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={consentAgreed}
                    onChange={(e) => setConsentAgreed(e.target.checked)}
                    className="mt-0.5 rounded border-[#B2D0C3] text-[#1B4332] focus:ring-[#1B4332]"
                  />
                  <span>
                    <strong>Biometric Processing Consent:</strong> I consent to ephemeral in-memory facial feature processing. Images are never stored on disk, never shared with third parties, and are discarded immediately after analysis.
                  </span>
                </label>
              </div>

              {errorMessage && (
                <div className="mt-3 text-xs text-red-600 flex items-center gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                  <span>{errorMessage}</span>
                </div>
              )}
            </div>

            <div className="mt-6 flex items-center justify-end gap-2 pt-4 border-t border-[#F0F0F0]">
              {selectedFile && (
                <Button size="sm" variant="ghost" onClick={handleReset}>
                  Clear
                </Button>
              )}
              <Button
                size="sm"
                variant="primary"
                disabled={!selectedFile || !consentAgreed}
                isLoading={isUploading}
                onClick={handleAnalyze}
                icon={<Camera className="h-3.5 w-3.5" />}
              >
                Analyze Facial Features
              </Button>
            </div>
          </div>

          {/* Results Card */}
          <div className="rounded-2xl border border-[#DEE7E1] bg-white p-5 shadow-xs flex flex-col">
            <h2 className="text-sm font-bold text-[#111B17] mb-1">Wellness Observations</h2>
            <p className="text-xs text-[#7A8F85] mb-4">
              Structural and color distribution results.
            </p>

            {isUploading ? (
              <div className="flex-1 flex flex-col items-center justify-center py-12 text-center text-xs text-[#7A8F85] space-y-3">
                <span className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-[#1B4332] border-t-transparent" />
                <p>Analyzing facial symmetry and lighting patterns...</p>
              </div>
            ) : result ? (
              <div className="space-y-4 flex-1 overflow-y-auto">
                <div className="p-3.5 rounded-xl bg-[#F0F5F2] border border-[#D5E2DB] text-xs">
                  <span className="font-semibold text-[#1B4332] block mb-1">Summary Note</span>
                  <p className="text-[#15241E] leading-relaxed">{result.summary}</p>
                </div>

                <div className="space-y-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#7A8F85]">
                    Detected Observations
                  </span>
                  {result.observations.map((obs, idx) => (
                    <div key={idx} className="p-3 rounded-xl bg-[#F9FAF9] border border-[#E8ECE9] text-xs">
                      <div className="font-semibold text-[#111B17]">{obs.feature}</div>
                      <div className="text-[#4C5F57] mt-0.5">{obs.observation}</div>
                      {obs.note && <div className="text-[11px] text-[#7A8F85] mt-1 italic">{obs.note}</div>}
                    </div>
                  ))}
                </div>

                <div className="p-3 rounded-xl bg-[#FFF8E1] border border-[#FFE082] text-[11px] text-[#8D6E63]">
                  <strong>Clinical Notice:</strong> {result.disclaimer}
                </div>
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center py-12 text-center text-xs text-[#9B9B9B] space-y-2">
                <FileImage className="h-8 w-8 text-[#DEE7E1]" />
                <p>Upload a photo and click analyze to view wellness feature insights.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
