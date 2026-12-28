import { useEffect, useState } from 'react'
import { api, getApiError } from '../../services/api'

interface Account {
  id: string
  email: string
  full_name: string
  role: string
  is_active: boolean
}

export function AdminAccountsPage() {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [error, setError] = useState('')

  function load() {
    api.get<Account[]>('/admin/accounts')
      .then((response) => setAccounts(response.data))
      .catch((caught) => setError(getApiError(caught)))
  }

  useEffect(load, [])

  async function setStatus(account: Account, is_active: boolean) {
    setError('')
    try {
      await api.patch(`/admin/accounts/${account.id}/status`, { is_active })
      load()
    } catch (caught) {
      setError(getApiError(caught))
    }
  }

  return (
    <section>
      <h1 className="text-2xl font-bold">Account management</h1>
      {error && <p className="mt-4 rounded-lg bg-red-50 p-3 text-red-700">{error}</p>}
      <div className="mt-5 overflow-x-auto rounded-xl border bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody>
            {accounts.map((account) => (
              <tr key={account.id} className="border-b last:border-0">
                <td className="px-4 py-3 font-medium">{account.full_name}</td>
                <td className="px-4 py-3">{account.email}</td>
                <td className="px-4 py-3 capitalize">{account.role}</td>
                <td className="px-4 py-3">
                  <button
                    onClick={() => setStatus(account, !account.is_active)}
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      account.is_active
                        ? 'bg-green-100 text-green-700'
                        : 'bg-red-100 text-red-700'
                    }`}
                  >
                    {account.is_active ? 'Active - deactivate' : 'Inactive - activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {accounts.length === 0 && <p className="p-5 text-slate-500">No accounts found.</p>}
      </div>
    </section>
  )
}
