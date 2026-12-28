import { useEffect, useState } from 'react'
import { api, getApiError } from '../../services/api'

interface Stats {
  total_patients: number
  active_patients: number
  total_doctors: number
  active_doctors: number
  total_appointments: number
  today_appointments: number
  pending_appointments: number
  confirmed_appointments: number
  completed_appointments: number
}

export function AdminDashboard() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get<Stats>('/admin/dashboard')
      .then((response) => setStats(response.data))
      .catch((caught) => setError(getApiError(caught)))
  }, [])

  if (error) return <p className="rounded-lg bg-red-50 p-4 text-red-700">{error}</p>
  if (!stats) return <p>Loading hospital statistics...</p>

  const cards = [
    ['Registered patients', stats.total_patients],
    ['Active patients', stats.active_patients],
    ['Registered doctors', stats.total_doctors],
    ['Active doctors', stats.active_doctors],
    ["Today's appointments", stats.today_appointments],
    ['Pending appointments', stats.pending_appointments],
    ['Confirmed appointments', stats.confirmed_appointments],
    ['Completed appointments', stats.completed_appointments],
  ]

  return (
    <section>
      <h1 className="text-2xl font-bold">Hospital overview</h1>
      <div className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(([label, value]) => (
          <article key={label as string} className="rounded-xl border bg-white p-5 shadow-sm">
            <p className="text-sm text-slate-500">{label}</p>
            <p className="mt-2 text-3xl font-bold text-blue-700">{value}</p>
          </article>
        ))}
      </div>
    </section>
  )
}
