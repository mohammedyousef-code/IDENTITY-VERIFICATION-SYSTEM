import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { LogOut, ShieldCheck, User, History, LayoutDashboard, Settings } from 'lucide-react'
import toast from 'react-hot-toast'

export default function Navbar() {
  const { user, logout, isAdmin } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    toast.success('Logged out')
    navigate('/login')
  }

  if (!user) return null

  return (
    <nav className="bg-blue-900 text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 flex items-center justify-between h-16">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-7 h-7 text-blue-300" />
          <span className="font-bold text-lg tracking-tight">IVS</span>
        </div>

        <div className="flex items-center gap-6 text-sm font-medium">
          <Link to="/dashboard" className="flex items-center gap-1 hover:text-blue-300 transition">
            <LayoutDashboard className="w-4 h-4" /> Dashboard
          </Link>
          <Link to="/verify" className="flex items-center gap-1 hover:text-blue-300 transition">
            <ShieldCheck className="w-4 h-4" /> Verify
          </Link>
          <Link to="/history" className="flex items-center gap-1 hover:text-blue-300 transition">
            <History className="w-4 h-4" /> History
          </Link>
          {isAdmin && (
            <Link to="/admin" className="flex items-center gap-1 hover:text-blue-300 transition">
              <Settings className="w-4 h-4" /> Admin
            </Link>
          )}
        </div>

        <div className="flex items-center gap-4">
          <span className="text-blue-200 text-sm">{user.first_name} {user.last_name}</span>
          <button onClick={handleLogout} className="flex items-center gap-1 hover:text-red-300 transition">
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </nav>
  )
}