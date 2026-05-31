import { useState, useCallback } from 'react'
import { faceAPI } from '../services/api'
import WebcamCapture from './WebcamCapture'
import {
  ShieldCheck, ShieldOff, CheckCircle, XCircle,
  X, Loader2, AlertTriangle,
} from 'lucide-react'
import toast from 'react-hot-toast'

/**
 * FaceVerifyModal
 * ──────────────
 * Props:
 *   isOpen    {boolean}            — controls visibility
 *   onClose   {() => void}         — called when modal closes
 *   onSuccess {(result) => void}   — called on MATCH
 *   onFailure {(result) => void}   — called on NO_MATCH (optional)
 *   userId    {string|null}        — override user to verify against (admin use)
 *   title     {string}             — modal heading
 */
export default function FaceVerifyModal({
  isOpen,
  onClose,
  onSuccess,
  onFailure,
  userId = null,
  title = 'Face Verification',
}) {
  const [step, setStep]       = useState('CAPTURE')  // CAPTURE | PROCESSING | RESULT
  const [image, setImage]     = useState(null)
  const [result, setResult]   = useState(null)
  const [error, setError]     = useState(null)

  // ── Reset state when modal re-opens ───────────────────────────
  const handleOpen = useCallback(() => {
    setStep('CAPTURE')
    setImage(null)
    setResult(null)
    setError(null)
  }, [])

  // ── Handle captured image ──────────────────────────────────────
  const handleCapture = useCallback((img) => {
    setImage(img)
    setError(null)
  }, [])

  // ── Submit verification ────────────────────────────────────────
  const handleVerify = async () => {
    if (!image) { toast.error('Please capture an image first'); return }

    setStep('PROCESSING')
    setError(null)

    try {
      const { data } = await faceAPI.verify(image, userId)
      setResult(data)
      setStep('RESULT')

      if (data.result === 'MATCH') {
        toast.success('Identity verified!')
        onSuccess?.(data)
      } else {
        toast.error('Verification failed')
        onFailure?.(data)
      }
    } catch (err) {
      const msg = err.response?.data?.detail || 'Verification error. Please try again.'
      setError(msg)
      setStep('CAPTURE')
      toast.error(msg)
    }
  }

  // ── Retry ──────────────────────────────────────────────────────
  const handleRetry = () => {
    setImage(null)
    setResult(null)
    setError(null)
    setStep('CAPTURE')
  }

  if (!isOpen) return null

  return (
    // Backdrop
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
      onClick={(e) => { if (e.target === e.currentTarget) onClose() }}
    >
      {/* Modal panel */}
      <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 overflow-hidden">

        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 bg-blue-900 text-white">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-blue-300" />
            <h2 className="font-semibold text-lg">{title}</h2>
          </div>
          <button
            onClick={onClose}
            className="text-blue-200 hover:text-white transition rounded-full p-1"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="px-6 py-6">

          {/* ── STEP: CAPTURE ── */}
          {step === 'CAPTURE' && (
            <div className="space-y-5">
              <p className="text-sm text-gray-600 text-center">
                Position your face within the guide and capture a clear photo.
              </p>

              {error && (
                <div className="flex items-start gap-2 bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">
                  <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <WebcamCapture
                onCapture={handleCapture}
                label="Capture Photo"
              />

              <div className="flex gap-3 pt-1">
                <button
                  onClick={onClose}
                  className="flex-1 py-2.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50 text-sm font-medium transition"
                >
                  Cancel
                </button>
                <button
                  onClick={handleVerify}
                  disabled={!image}
                  className="flex-1 py-2.5 rounded-lg bg-blue-700 hover:bg-blue-800 disabled:opacity-40 text-white text-sm font-semibold transition flex items-center justify-center gap-2"
                >
                  <ShieldCheck className="w-4 h-4" />
                  Verify
                </button>
              </div>
            </div>
          )}

          {/* ── STEP: PROCESSING ── */}
          {step === 'PROCESSING' && (
            <div className="flex flex-col items-center justify-center py-12 gap-4">
              <Loader2 className="w-12 h-12 text-blue-600 animate-spin" />
              <p className="text-gray-600 font-medium">Analysing face...</p>
              <p className="text-xs text-gray-400">Running ArcFace recognition pipeline</p>
            </div>
          )}

          {/* ── STEP: RESULT ── */}
          {step === 'RESULT' && result && (
            <div className="space-y-5">
              {/* Result banner */}
              <div className={`rounded-xl p-5 text-center border-2 ${
                result.result === 'MATCH'
                  ? 'bg-green-50 border-green-400 text-green-800'
                  : 'bg-red-50 border-red-400 text-red-800'
              }`}>
                <div className="flex justify-center mb-3">
                  {result.result === 'MATCH'
                    ? <CheckCircle className="w-14 h-14 text-green-500" />
                    : <XCircle   className="w-14 h-14 text-red-500" />}
                </div>
                <p className="font-bold text-2xl tracking-wide">{result.result}</p>
                <p className="text-sm mt-1 opacity-75">
                  {result.result === 'MATCH'
                    ? 'Identity verified successfully'
                    : 'Identity could not be verified'}
                </p>
              </div>

              {/* Metrics */}
              <div className="grid grid-cols-3 gap-3 text-center text-sm">
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="font-bold text-lg text-gray-800">
                    {(result.similarity_score * 100).toFixed(1)}%
                  </p>
                  <p className="text-xs text-gray-500">Similarity</p>
                </div>
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="font-bold text-lg text-gray-800">
                    {(result.threshold * 100).toFixed(0)}%
                  </p>
                  <p className="text-xs text-gray-500">Threshold</p>
                </div>
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="font-bold text-lg text-gray-800">
                    {result.processing_ms}ms
                  </p>
                  <p className="text-xs text-gray-500">Speed</p>
                </div>
              </div>

              {/* Similarity bar */}
              <div>
                <div className="flex justify-between text-xs text-gray-500 mb-1">
                  <span>Similarity score</span>
                  <span>{(result.similarity_score * 100).toFixed(1)}%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2.5">
                  <div
                    className={`h-2.5 rounded-full transition-all duration-700 ${
                      result.result === 'MATCH' ? 'bg-green-500' : 'bg-red-500'
                    }`}
                    style={{ width: `${Math.min(result.similarity_score * 100, 100)}%` }}
                  />
                </div>
                <div
                  className="mt-1 h-3 flex items-center"
                  style={{ paddingLeft: `${result.threshold * 100}%` }}
                >
                  <span className="text-xs text-gray-400 -translate-x-1/2">▲ threshold</span>
                </div>
              </div>

              {/* Actions */}
              <div className="flex gap-3 pt-1">
                <button
                  onClick={handleRetry}
                  className="flex-1 py-2.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50 text-sm font-medium transition"
                >
                  Try Again
                </button>
                <button
                  onClick={onClose}
                  className={`flex-1 py-2.5 rounded-lg text-white text-sm font-semibold transition ${
                    result.result === 'MATCH'
                      ? 'bg-green-600 hover:bg-green-700'
                      : 'bg-gray-700 hover:bg-gray-800'
                  }`}
                >
                  {result.result === 'MATCH' ? 'Continue' : 'Close'}
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Footer — verification ID */}
        {result?.verification_id && (
          <div className="px-6 pb-4 text-center">
            <p className="text-xs text-gray-400 font-mono">
              ID: {result.verification_id}
            </p>
          </div>
        )}
      </div>
    </div>
  )
}