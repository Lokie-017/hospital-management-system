import { useEffect, useState } from 'react'
import { api, getApiError } from '../../services/api'

interface Appointment {
  id: string
  appointment_date: string
  start_time: string
  end_time: string
  status: string
  reason_for_visit: string
}

export function DoctorDashboard() {
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api.get<Appointment[]>('/appointments/my')
      .then((response) => setAppointments(response.data))
      .catch((caught) => setError(getApiError(caught)))
  }, [])

  const today = new Date().toISOString().slice(0, 10)
  const todaysAppointments = appointments.filter(
    (appointment) => appointment.appointment_date === today,
  )

  return (
    <section>
      <h1 className="text-2xl font-bold">Doctor dashboard</h1>
      {error && <p className="mt-4 rounded-lg bg-red-50 p-3 text-red-700">{error}</p>}
      <article className="mt-5 rounded-xl border bg-white p-5">
        <h2 className="font-semibold">Today's appointments</h2>
        {todaysAppointments.length === 0 && <p className="mt-3 text-slate-500">No appointments today.</p>}
        {todaysAppointments.map((appointment) => (
          <div key={appointment.id} className="mt-3 border-t pt-3 text-sm">
            <p>{appointment.start_time} - {appointment.end_time}</p>
            <p className="text-slate-500">{appointment.reason_for_visit}</p>
          </div>
        ))}
      </article>
    </section>
  )
}

export function DoctorAppointmentsPage() {
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api.get<Appointment[]>('/appointments/my')
      .then((response) => setAppointments(response.data))
      .catch((caught) => setError(getApiError(caught)))
  }, [])

  return (
    <section>
      <h1 className="text-2xl font-bold">Appointments</h1>
      {error && <p className="mt-4 text-red-700">{error}</p>}
      <div className="mt-5 grid gap-4">
        {appointments.map((appointment) => (
          <article key={appointment.id} className="rounded-xl border bg-white p-5">
            <p className="font-semibold">{appointment.appointment_date}</p>
            <p className="text-sm text-slate-600">{appointment.start_time} - {appointment.end_time}</p>
            <p className="mt-2 text-sm capitalize">{appointment.status}</p>
          </article>
        ))}
        {appointments.length === 0 && <p className="text-slate-500">No appointments found.</p>}
      </div>
    </section>
  )
}
