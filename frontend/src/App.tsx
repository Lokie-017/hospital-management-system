import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ProtectedRoute } from './components/common/ProtectedRoute'
import { RoleLayout } from './layouts/RoleLayout'
import { AuthPage } from './pages/auth/AuthPage'
import { AdminDashboard } from './pages/dashboard/AdminDashboard'
import { AdminAccountsPage } from './pages/admin/AdminAccounts'
import {
  DoctorSearchPage,
  PatientAppointmentsPage,
  PatientDashboard,
  PatientProfilePage,
} from './pages/patient/PatientPages'
import { DoctorAppointmentsPage, DoctorDashboard } from './pages/doctor/DoctorPages'

function DashboardRedirect() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to={`/${user.role}`} replace />
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route path="/dashboard" element={<DashboardRedirect />} />

      <Route element={<ProtectedRoute roles={['patient']} />}>
        <Route element={<RoleLayout role="patient" />}>
          <Route path="/patient" element={<PatientDashboard />} />
          <Route path="/patient/profile" element={<PatientProfilePage />} />
          <Route path="/patient/doctors" element={<DoctorSearchPage />} />
          <Route path="/patient/appointments" element={<PatientAppointmentsPage />} />
        </Route>
      </Route>

      <Route element={<ProtectedRoute roles={['doctor']} />}>
        <Route element={<RoleLayout role="doctor" />}>
          <Route path="/doctor" element={<DoctorDashboard />} />
          <Route path="/doctor/appointments" element={<DoctorAppointmentsPage />} />
        </Route>
      </Route>

      <Route element={<ProtectedRoute roles={['admin']} />}>
        <Route element={<RoleLayout role="admin" />}>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/admin/accounts" element={<AdminAccountsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
