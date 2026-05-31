import { useRef, useCallback, useState } from 'react'
import Webcam from 'react-webcam'
import { Camera, RotateCcw } from 'lucide-react'

const VIDEO_CONSTRAINTS = {
  width: 640,
  height: 480,
  facingMode: 'user',
}

export default function WebcamCapture({ onCapture, label = 'Capture' }) {
  const webcamRef = useRef(null)
  const [preview, setPreview] = useState(null)
  const [error, setError] = useState(null)

  const capture = useCallback(() => {
    const imageSrc = webcamRef.current?.getScreenshot()
    if (imageSrc) {
      setPreview(imageSrc)
      onCapture(imageSrc)
    }
  }, [onCapture])

  const reset = () => {
    setPreview(null)
    onCapture(null)
  }

  return (
    <div className="flex flex-col items-center gap-4">
      {!preview ? (
        <>
          <div className="relative rounded-xl overflow-hidden border-2 border-blue-400 shadow-lg">
            <Webcam
              ref={webcamRef}
              audio={false}
              screenshotFormat="image/jpeg"
              videoConstraints={VIDEO_CONSTRAINTS}
              onUserMediaError={() => setError('Camera access denied')}
              className="w-80 h-60 object-cover"
            />
            {/* Face guide overlay */}
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              <div className="w-40 h-48 border-2 border-blue-400 border-dashed rounded-full opacity-60" />
            </div>
          </div>
          {error && <p className="text-red-500 text-sm">{error}</p>}
          <button
            onClick={capture}
            className="flex items-center gap-2 bg-blue-700 hover:bg-blue-800 text-white px-6 py-2.5 rounded-lg font-medium transition"
          >
            <Camera className="w-4 h-4" /> {label}
          </button>
        </>
      ) : (
        <>
          <img src={preview} alt="Captured" className="w-80 h-60 object-cover rounded-xl border-2 border-green-400" />
          <button
            onClick={reset}
            className="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition"
          >
            <RotateCcw className="w-4 h-4" /> Retake
          </button>
        </>
      )}
    </div>
  )
}