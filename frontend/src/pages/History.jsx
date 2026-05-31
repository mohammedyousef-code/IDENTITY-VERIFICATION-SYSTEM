import { useEffect, useState } from 'react'
import { historyAPI } from '../services/api'
import { CheckCircle, XCircle, ChevronLeft, ChevronRight } from 'lucide-react'
import Loader from '../components/Loader'
import toast from 'react-hot-toast'

export default function History() {
  const [data, setData] = useState({ data: [], total: 0, page: 1, pages: 1 })
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)

  const load = (p) => {
    setLoading(true)
    historyAPI.getHistory(p, 20)
      .then(({ data: res }) => setData(res))
      .catch(() => toast.error('Failed to load history'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load(page) }, [page])

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-800 mb-6">Verification History</h1>

      <div className="bg-white rounded-2xl shadow overflow-hidden">
        {loading ? <Loader /> : data.data.length === 0 ? (
          <p className="text-center text-gray-400 py-12">No verification history found.</p>
        ) : (
          <>
            <table className="w-full text-sm">
              <thead className="bg-blue-900 text-white">
                <tr>
                  {['Date & Time', 'Result', 'Similarity', 'Threshold', 'Time (ms)', 'IP'].map(h => (
                    <th key={h} className="px-4 py-3 text-left font-medium">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.data.map((item, i) => (
                  <tr key={item.id} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                    <td className="px-4 py-3 text-gray-600">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`flex items-center gap-1 font-semibold ${
                        item.result === 'MATCH' ? 'text-green-600' : 'text-red-600'
                      }`}>
                        {item.result === 'MATCH'
                          ? <CheckCircle className="w-4 h-4" />
                          : <XCircle className="w-4 h-4" />}
                        {item.result}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-gray-700">
                      {(item.similarity_score * 100).toFixed(1)}%
                    </td>
                    <td className="px-4 py-3 text-gray-500">
                      {(item.threshold_used * 100).toFixed(0)}%
                    </td>
                    <td className="px-4 py-3 text-gray-500">{item.processing_ms ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-400 font-mono text-xs">
                      {item.ip_address || '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {/* Pagination */}
            <div className="flex items-center justify-between px-4 py-3 border-t">
              <p className="text-sm text-gray-500">
                {data.total} total • Page {data.page} of {data.pages}
              </p>
              <div className="flex gap-2">
                <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
                  className="p-1.5 rounded hover:bg-gray-100 disabled:opacity-40">
                  <ChevronLeft className="w-5 h-5" />
                </button>
                <button onClick={() => setPage(p => Math.min(data.pages, p + 1))} disabled={page === data.pages}
                  className="p-1.5 rounded hover:bg-gray-100 disabled:opacity-40">
                  <ChevronRight className="w-5 h-5" />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}