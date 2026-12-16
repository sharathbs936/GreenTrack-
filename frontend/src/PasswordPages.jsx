import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { AuthFrame } from './AuthPages'
import { useAuth } from './auth'
import { Button, Field } from './components'
import api, { messageFromError } from './api'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setMessage('')
    setError('')
    setBusy(true)
    try {
      const { data } = await api.post('/auth/forgot-password', { email })
      setMessage(data.message)
    } catch (requestError) {
      setError(messageFromError(requestError))
    } finally {
      setBusy(false)
    }
  }

  return <AuthFrame intro="ACCOUNT RECOVERY" title="Reset your password">
    <p className="mt-3 text-sm leading-6 text-[#7e8981]">Enter your account email. If recovery email is enabled, we’ll send a one-time link that expires in 30 minutes.</p>
    <form onSubmit={submit} className="mt-6 space-y-4">
      <Field required type="email" label="Email address" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} />
      {message && <p role="status" className="rounded-xl bg-forest-50 px-3 py-2 text-sm text-forest-800">{message}</p>}
      {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      <Button type="submit" disabled={busy} className="w-full py-3">{busy ? 'Sending…' : 'Send reset link'}</Button>
    </form>
    <Link to="/login" className="mt-6 block text-center text-sm font-semibold text-forest-700 hover:underline">Back to sign in</Link>
  </AuthFrame>
}

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const token = searchParams.get('token') || ''
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (password !== confirm) {
      setError('Passwords do not match.')
      return
    }
    setBusy(true)
    try {
      await api.post('/auth/reset-password', { token, password })
      navigate('/login', { replace: true, state: { passwordReset: true } })
    } catch (requestError) {
      setError(messageFromError(requestError))
    } finally {
      setBusy(false)
    }
  }

  return <AuthFrame intro="ACCOUNT RECOVERY" title="Choose a new password">
    {!token ? <p role="alert" className="mt-4 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">This reset link is incomplete. Request a new one to continue.</p> :
      <form onSubmit={submit} className="mt-6 space-y-4">
        <Field required minLength={12} maxLength={128} type="password" autoComplete="new-password" label="New password (at least 12 characters)" value={password} onChange={(event) => setPassword(event.target.value)} />
        <Field required minLength={12} maxLength={128} type="password" autoComplete="new-password" label="Confirm new password" value={confirm} onChange={(event) => setConfirm(event.target.value)} />
        {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
        <Button type="submit" disabled={busy} className="w-full py-3">{busy ? 'Updating…' : 'Update password'}</Button>
      </form>}
    <Link to="/forgot-password" className="mt-6 block text-center text-sm font-semibold text-forest-700 hover:underline">Request another reset link</Link>
  </AuthFrame>
}

export function PasswordChangeForm() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ current_password: '', new_password: '', confirm: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (form.new_password !== form.confirm) {
      setError('New passwords do not match.')
      return
    }
    setBusy(true)
    try {
      await api.post('/auth/change-password', {
        current_password: form.current_password,
        new_password: form.new_password,
      })
      await logout()
      navigate('/login', { replace: true, state: { passwordChanged: true } })
    } catch (requestError) {
      setError(messageFromError(requestError))
    } finally {
      setBusy(false)
    }
  }

  return <form onSubmit={submit} className="space-y-4">
    <Field required type="password" autoComplete="current-password" label="Current password" value={form.current_password} onChange={(event) => setForm({ ...form, current_password: event.target.value })} />
    <Field required minLength={12} maxLength={128} type="password" autoComplete="new-password" label="New password (at least 12 characters)" value={form.new_password} onChange={(event) => setForm({ ...form, new_password: event.target.value })} />
    <Field required minLength={12} maxLength={128} type="password" autoComplete="new-password" label="Confirm new password" value={form.confirm} onChange={(event) => setForm({ ...form, confirm: event.target.value })} />
    {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
    <Button type="submit" disabled={busy}>{busy ? 'Updating…' : 'Change password'}</Button>
  </form>
}
