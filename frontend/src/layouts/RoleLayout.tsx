import { Link, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import type { UserRole } from '../types/auth'

const navigation: Record<UserRole, Array<{ label: string; to: string }>> = {
  patient: [
    { label: 'Dashboard', to: '/patient' },
    { label: 'Profile', to: '/patient/profile' },
    { label: 'Doctors', to: '/patient/doctors' },
    { label: 'Appointments', to: '/patient/appointments' },
  ],
  doctor: [
    { label: 'Dashboard', to: '/doctor' },
    { label: 'Appointments', to: '/doctor/appointments' },
  ],
  admin: [
    { label: 'Dashboard', to: '/admin' },
    { label: 'Accounts', to: '/admin/accounts' },
  ],
}

export function RoleLayout({ role }: { role: UserRole }) {
  const { user, signOut } = useAuth()
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 md:flex">
      <aside className="border-b border-slate-200 bg-white p-4 md:w-64 md:border-b-0 md:border-r">
        <Link to={`/${role}`} className="block text-lg font-bold text-blue-700">
          HMS {role[0].toUpperCase() + role.slice(1)}
        </Link>
        <nav className="mt-5 flex flex-wrap gap-2 md:flex-col">
          {navigation[role].map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-blue-50 hover:text-blue-700"
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="mt-5 border-t pt-4">
          <p className="truncate text-sm font-semibold">{user?.full_name}</p>
          <button
            type="button"
            onClick={signOut}
            className="mt-2 text-sm font-medium text-red-600"
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-4 md:p-8">
        <Outlet />
      </main>
    </div>
  )
}
