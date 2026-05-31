import { useEffect, useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { faceAPI, historyAPI } from '../services/api'
import { Link } from 'react-router-dom'
import { ShieldCheck, ShieldOff, CheckCircle, XCircle, Clock } from 'lucide-react'
import Loader from '../components/Loader'
import toast from 'react-hot-toast'

export default function Dashboard() {
  const { user } = useAuth()
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    historyAPI.getHistory(1, 5)
      .then(({ data }) => setHistory(data.data))
      .catch(() => toast.error('Failed to load history'))
      .finally(() => setLoading(false))
  }, [])

  const stats = {
    total: history.length,
    matches: history.filter(h => h.result === 'MATCH').length,
    noMatch: history.filter(h => h.result === 'NO_MATCH').length,
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      {/* Welcome card */}
      <div className="bg-gradient-to-r from-blue-800 to-blue-600 text-white rounded-2xl p-6 mb-8 shadow-lg">
        <h1 className="text-2xl font-bold mb-1">Welcome, {user?.first_name}!</h1>
        <p className="text-blue-100 text-sm">Identity Verification System Dashboard</p>
        <div className="flex items-center gap-2 mt-4">
          {user?.face_enrolled
            ? <><ShieldCheck className="w-5 h-5 text-green-300" /><span className="text-green-200 text-sm font-medium">Face Enrolled</span></>
            : <><ShieldOff className="w-5 h-5 text-yellow-300" /><span className="text-yellow-200 text-sm font-medium">Face not enrolled — <Link to="/verify" className="underline">Enroll now</Link></span></>
          }
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        {[
          { label: 'Total Verifications', value: stats.total, icon: <Clock className="w-6 h-6 text-blue-500" /> },
          { label: 'Matches', value: stats.matches, icon: <CheckCircle className="w-6 h-6 text-green-500" /> },
          { label: 'No Match', value: stats.noMatch, icon: <XCircle className="w-6 h-6 text-red-500" /> },
        ].map(({ label, value, icon }) => (
          <div key={label} className="bg-white rounded-xl shadow p-5 flex items-center gap-4">
            {icon}
            <div>
              <p className="text-2xl font-bold text-gray-800">{value}</p>
              <p className="text-xs text-gray-500">{label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Recent history */}
      <div className="bg-white rounded-2xl shadow p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="font-semibold text-gray-800">Recent Verifications</h2>
          <Link to="/history" className="text-blue-600 text-sm hover:underline">View all</Link>
        </div>
        {loading ? <Loader text="Loading history..." /> : (
          history.length === 0
            ? <p className="text-gray-400 text-sm text-center py-6">No verifications yet</p>
            : <div className="space-y-3">
                {history.map(h => (
                  <div key={h.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                    <div className="flex items-center gap-3">
                      {h.result === 'MATCH'
                        ? <CheckCircle className="w-5 h-5 text-green-500" />
                        : <XCircle className="w-5 h-5 text-red-500" />}
                      <div>
                        <p className="text-sm font-medium text-gray-700">{h.result}</p>
                        <p className="text-xs text-gray-400">
                          {new Date(h.created_at).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <span className="text-sm text-gray-500">
                      Score: <strong>{(h.similarity_score * 100).toFixed(1)}%</strong>
                    </span>
                  </div>
                ))}
              </div>
        )}
      </div>
    </div>
  )
}