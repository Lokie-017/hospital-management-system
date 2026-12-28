import { useEffect, useState, type FormEvent } from 'react'
import { api, getApiError } from '../../services/api'

interface PatientProfile {
  id: string
  full_name: string
  email: string
  date_of_birth: string | null
  gender: string
  phone_number: string | null
  address: string | null
  emergency_contact_name: string | null
  emergency_contact_phone: string | null
}

interface Doctor {
  id: string
  full_name: string
  specialization: string
  qualification: string
  consultation_fee: string
  is_available: boolean
  department: { name: string } | null
}

export function PatientDashboard() {
  const [appointments, setAppointments] = useState<Record<string, string>[] | null>(null)
  useEffect(() => {
    api.get<Record<string, string>[]>('/appointments/my')
      .then((response) => setAppointments(response.data))
      .catch(() => setAppointments([]))
  }, [])
  return (
    <section>
      <h1 className="text-2xl font-bold">Patient dashboard</h1>
      <article className="mt-5 rounded-xl border bg-white p-5 shadow-sm">
        <h2 className="font-semibold">Appointments</h2>
        {appointments === null && <p className="mt-3 text-slate-500">Loading...</p>}
        {appointments?.length === 0 && <p className="mt-3 text-slate-500">No appointments found.</p>}
        {appointments?.map((appointment) => (
          <div key={appointment.id} className="mt-3 border-t pt-3 text-sm">
            <p>{appointment.appointment_date} at {appointment.start_time}</p>
            <p className="capitalize text-slate-500">{appointment.status}</p>
          </div>
        ))}
      </article>
    </section>
  )
}

export function PatientProfilePage() {
  const [profile, setProfile] = useState<PatientProfile | null>(null)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState('')

  useEffect(() => {
    api.get<PatientProfile>('/patients/me')
      .then((response) => setProfile(response.data))
      .catch((caught) => setError(getApiError(caught)))
  }, [])

  async function save(event: FormEvent) {
    event.preventDefault()
    if (!profile) return
    setError('')
    setSaved('')
    try {
      const response = await api.put<PatientProfile>('/patients/me', profile)
      setProfile(response.data)
      setSaved('Profile saved.')
    } catch (caught) {
      setError(getApiError(caught))
    }
  }

  if (error) return <p className="rounded-lg bg-red-50 p-4 text-red-700">{error}</p>
  if (!profile) return <p>Loading profile...</p>
  return (
    <section className="max-w-3xl">
      <h1 className="text-2xl font-bold">My profile</h1>
      <form onSubmit={save} className="mt-5 grid gap-4 rounded-xl border bg-white p-5 sm:grid-cols-2">
        {[
          ['Phone number', 'phone_number'],
          ['Address', 'address'],
          ['Emergency contact', 'emergency_contact_name'],
          ['Emergency phone', 'emergency_contact_phone'],
        ].map(([label, field]) => (
          <label key={field} className="text-sm font-medium">
            {label}
            <input
              value={(profile[field as keyof PatientProfile] as string) || ''}
              onChange={(event) => setProfile({ ...profile, [field]: event.target.value })}
              className="mt-1 w-full rounded-lg border px-3 py-2"
            />
          </label>
        ))}
        {saved && <p className="text-sm text-green-700 sm:col-span-2">{saved}</p>}
        <button className="rounded-lg bg-blue-600 px-4 py-2 font-semibold text-white sm:col-span-2">
          Save profile
        </button>
      </form>
    </section>
  )
}

export function DoctorSearchPage() {
  const [doctors, setDoctors] = useState<Doctor[]>([])
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')

  async function load() {
    try {
      const response = await api.get<Doctor[]>('/doctors', {
        params: { specialization: search || undefined },
      })
      setDoctors(response.data)
    } catch (caught) {
      setError(getApiError(caught))
    }
  }

  useEffect(() => { void load() }, [])
  return (
    <section>
      <h1 className="text-2xl font-bold">Find a doctor</h1>
      <div className="mt-4 flex gap-2">
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Specialization" className="w-full max-w-sm rounded-lg border px-3 py-2" />
        <button onClick={load} className="rounded-lg bg-blue-600 px-4 py-2 text-white">Search</button>
      </div>
      {error && <p className="mt-4 text-red-700">{error}</p>}
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        {doctors.map((doctor) => (
          <article key={doctor.id} className="rounded-xl border bg-white p-5">
            <h2 className="font-bold">{doctor.full_name}</h2>
            <p className="text-sm text-slate-600">{doctor.specialization}</p>
            <p className="mt-2 text-sm">Fee: {doctor.consultation_fee}</p>
          </article>
        ))}
      </div>
      {doctors.length === 0 && <p className="mt-5 text-slate-500">No doctors found.</p>}
    </section>
  )
}

export function PatientAppointmentsPage() {
  return <section><h1 className="text-2xl font-bold">Appointments</h1><p className="mt-4 text-slate-500">Use the API-backed appointment workflow in development.</p></section>
}
