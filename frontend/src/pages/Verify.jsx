import { useState } from 'react'
import { faceAPI } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import WebcamCapture from '../components/WebcamCapture'
import { CheckCircle, XCircle, ShieldCheck, AlertCircle } from 'lucide-react'
import toast from 'react-hot-toast'

const STEPS = ['ENROLL', 'VERIFY']

export default function Verify() {
  const { user, loadUser } = useAuth()
  const [mode, setMode] = useState('verify') // 'enroll' | 'verify'
  const [enrollImages, setEnrollImages] = useState([])
  const [capturedImage, setCapturedImage] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  // ── Enrolment ────────────────────────────────────────────
  const addEnrollImage = (img) => {
    if (img) setEnrollImages(prev => [...prev, img])
  }

  const handleEnroll = async () => {
    if (enrollImages.length < 3) {
      toast.error('Please capture at least 3 images'); return
    }
    setLoading(true)
    try {
      const { data } = await faceAPI.enroll(enrollImages)
      toast.success(`Enrolled successfully! Quality: ${(data.quality_score * 100).toFixed(0)}%`)
      await loadUser()
      setEnrollImages([])
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Enrollment failed')
    } finally {
      setLoading(false)
    }
  }

  // ── Verification ─────────────────────────────────────────
  const handleVerify = async () => {
    if (!capturedImage) { toast.error('Please capture an image'); return }
    setLoading(true)
    setResult(null)
    try {
      const { data } = await faceAPI.verify(capturedImage)
      setResult(data)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Verification failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-800 mb-2 flex items-center gap-2">
        <ShieldCheck className="w-7 h-7 text-blue-700" /> Face Authentication
      </h1>

      {/* Mode switch */}
      <div className="flex rounded-xl overflow-hidden border border-gray-200 mb-8 w-fit">
        {['verify', 'enroll'].map(m => (
          <button
            key={m}
            onClick={() => { setMode(m); setResult(null) }}
            className={`px-6 py-2 text-sm font-medium capitalize transition ${
              mode === m ? 'bg-blue-700 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'
            }`}
          >
            {m === 'enroll' ? '📷 Enroll Face' : '🔍 Verify'}
          </button>
        ))}
      </div>

      <div className="bg-white rounded-2xl shadow p-6">
        {mode === 'enroll' ? (
          <div className="space-y-4">
            <p className="text-sm text-gray-600">
              Capture <strong>3–5 photos</strong> from slightly different angles for best accuracy.
            </p>
            <div className="flex gap-2 flex-wrap mb-2">
              {enrollImages.map((img, i) => (
                <img key={i} src={img} alt={`Capture ${i+1}`}
                  className="w-16 h-16 object-cover rounded-lg border-2 border-green-400" />
              ))}
            </div>
            <WebcamCapture onCapture={addEnrollImage} label={`Capture (${enrollImages.length}/5)`} />
            <div className="flex gap-3 mt-2">
              <button
                onClick={handleEnroll}
                disabled={loading || enrollImages.length < 3}
                className="flex-1 bg-blue-700 hover:bg-blue-800 disabled:opacity-50 text-white font-semibold py-3 rounded-lg transition"
              >
                {loading ? 'Enrolling...' : '✅ Enroll Now'}
              </button>
              <button
                onClick={() => setEnrollImages([])}
                className="px-4 text-gray-500 hover:text-gray-800 border border-gray-200 rounded-lg transition"
              >
                Clear
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {!user?.face_enrolled && (
              <div className="flex items-center gap-2 bg-yellow-50 border border-yellow-200 text-yellow-800 rounded-lg p-3 text-sm">
                <AlertCircle className="w-4 h-4" />
                Please enroll your face first before verifying.
              </div>
            )}
            <WebcamCapture onCapture={setCapturedImage} label="Capture for Verification" />
            <button
              onClick={handleVerify}
              disabled={loading || !capturedImage || !user?.face_enrolled}
              className="w-full bg-blue-700 hover:bg-blue-800 disabled:opacity-50 text-white font-semibold py-3 rounded-lg transition"
            >
              {loading ? 'Verifying...' : '🔍 Verify Identity'}
            </button>

            {result && (
              <div className={`rounded-xl p-5 border-2 ${
                result.result === 'MATCH'
                  ? 'bg-green-50 border-green-400 text-green-800'
                  : 'bg-red-50 border-red-400 text-red-800'
              }`}>
                <div className="flex items-center gap-3 mb-3">
                  {result.result === 'MATCH'
                    ? <CheckCircle className="w-8 h-8 text-green-500" />
                    : <XCircle className="w-8 h-8 text-red-500" />}
                  <div>
                    <p className="font-bold text-xl">{result.result}</p>
                    <p className="text-sm opacity-80">
                      {result.result === 'MATCH' ? 'Identity verified successfully' : 'Identity could not be verified'}
                    </p>
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-3 text-sm">
                  <div className="bg-white bg-opacity-60 rounded-lg p-3 text-center">
                    <p className="font-bold text-lg">{(result.similarity_score * 100).toFixed(1)}%</p>
                    <p className="opacity-70">Similarity</p>
                  </div>
                  <div className="bg-white bg-opacity-60 rounded-lg p-3 text-center">
                    <p className="font-bold text-lg">{(result.threshold * 100).toFixed(0)}%</p>
                    <p className="opacity-70">Threshold</p>
                  </div>
                  <div className="bg-white bg-opacity-60 rounded-lg p-3 text-center">
                    <p className="font-bold text-lg">{result.processing_ms}ms</p>
                    <p className="opacity-70">Processing</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}