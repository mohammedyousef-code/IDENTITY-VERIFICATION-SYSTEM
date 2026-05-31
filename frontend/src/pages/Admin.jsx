import { useEffect, useState } from 'react'
import { adminAPI } from '../services/api'
import { UserCheck, UserX, BarChart2, Users } from 'lucide-react'
import Loader from '../components/Loader'
import toast from 'react-hot-toast'

export default function Admin() {
  const [users, setUsers] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const [usersRes, statsRes] = await Promise.all([
        adminAPI.getUsers(), adminAPI.getStats()
      ])
      setUsers(usersRes.data)
      setStats(statsRes.data)
    } catch {
      toast.error('Failed to load admin data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const toggleSuspend = async (user) => {
    try {
      if (user.status === 'SUSPENDED') {
        await adminAPI.activateUser(user.id)
        toast.success('User activated')
      } else {
        await adminAPI.suspendUser(user.id)
        toast.success('User suspended')
      }
      load()
    } catch { toast.error('Action failed') }
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-800 mb-6 flex items-center gap-2">
        <Users className="w-7 h-7 text-blue-700" /> Admin Dashboard
      </h1>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-4 gap-4 mb-8">
          {[
            { label: 'Total Users', value: stats.total_users, color: 'bg-blue-100 text-blue-700' },
            { label: 'Total Verifications', value: stats.total_verifications, color: 'bg-purple-100 text-purple-700' },
            { label: 'Matches', value: stats.total_matches, color: 'bg-green-100 text-green-700' },
            { label: 'Success Rate', value: `${stats.success_rate}%`, color: 'bg-orange-100 text-orange-700' },
          ].map(({ label, value, color }) => (
            <div key={label} className={`rounded-xl p-4 ${color}`}>
              <p className="text-2xl font-bold">{value}</p>
              <p className="text-sm font-medium opacity-80">{label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Users table */}
      <div className="bg-white rounded-2xl shadow overflow-hidden">
        <div className="px-6 py-4 border-b">
          <h2 className="font-semibold text-gray-800">User Management</h2>
        </div>
        {loading ? <Loader /> : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-gray-600">
              <tr>
                {['Name', 'Email', 'Status', 'Face', 'Joined', 'Actions'].map(h => (
                  <th key={h} className="px-4 py-3 text-left font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {users.map((u, i) => (
                <tr key={u.id} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                  <td className="px-4 py-3 font-medium">{u.first_name} {u.last_name}</td>
                  <td className="px-4 py-3 text-gray-600">{u.email}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                      u.status === 'ACTIVE' ? 'bg-green-100 text-green-700' :
                      u.status === 'PENDING' ? 'bg-yellow-100 text-yellow-700' :
                      'bg-red-100 text-red-700'
                    }`}>
                      {u.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {u.face_enrolled
                      ? <UserCheck className="w-5 h-5 text-green-500" />
                      : <UserX className="w-5 h-5 text-gray-400" />}
                  </td>
                  <td className="px-4 py-3 text-gray-500">
                    {new Date(u.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() => toggleSuspend(u)}
                      className={`text-xs font-medium px-3 py-1 rounded-lg transition ${
                        u.status === 'SUSPENDED'
                          ? 'bg-green-100 text-green-700 hover:bg-green-200'
                          : 'bg-red-100 text-red-700 hover:bg-red-200'
                      }`}
                    >
                      {u.status === 'SUSPENDED' ? 'Activate' : 'Suspend'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}