import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { authRequest } from '../src/auth'
import { validateAccount } from '../src/validation'

export default function AccountForm({ signup = false, onLogin }) {
  const navigate = useNavigate()
  const { state } = useLocation()
  const [values, setValues] = useState({ name: '', email: '', phone: '', password: '', confirm: '' })
  const [touched, setTouched] = useState({})
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const errors = validateAccount(values, signup)
  const disabled = busy || Object.keys(errors).length > 0

  function field(key, label, type, autoComplete, placeholder) {
    const error = touched[key] && errors[key]
    return <div>
      <label htmlFor={key} className="font-medium">{label}</label>
      <input id={key} name={key} type={type} autoComplete={autoComplete} required
        placeholder={placeholder} value={values[key]} inputMode={key === 'phone' ? 'numeric' : undefined}
        aria-invalid={Boolean(error)} aria-describedby={error ? `${key}-error` : undefined}
        className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2.5 focus:outline-rose-700 aria-invalid:border-red-600 aria-invalid:bg-red-50"
        onBlur={() => setTouched(previous => ({ ...previous, [key]: true }))}
        onChange={event => {
          setValues({ ...values, [key]: event.target.value })
          setTouched({ ...touched, [key]: true })
          setMessage('')
        }} />
      {error && <p id={`${key}-error`} className="mt-1 text-xs font-medium text-red-700">{error}</p>}
    </div>
  }

  async function submit(event) {
    event.preventDefault()
    if (disabled) return
    setBusy(true)
    setMessage('')
    try {
      if (signup) {
        await authRequest('signup', values)
        navigate('/login', { replace: true, state: { registered: true } })
      } else {
        const { user } = await authRequest('login', { email: values.email, password: values.password })
        onLogin(user)
        navigate('/', { replace: true })
      }
    } catch (error) {
      setMessage(error.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className="mx-auto my-6 max-w-md rounded-xl bg-white p-6 text-sm text-stone-700 shadow-lg">
    <h1 className="text-center text-2xl font-bold text-stone-900">{signup ? 'Create an account' : 'Welcome back'}</h1>
    <p className="mt-2 text-center">{signup ? 'Sign up to discover your next favourite meal.' : 'Log in to explore the menu.'}</p>
    {!signup && state?.registered && <p role="status" className="mt-4 rounded-lg bg-green-50 p-3 text-green-800">Account created. Log in to continue.</p>}
    <form noValidate onSubmit={submit} className="my-5 grid gap-4">
      {signup && field('name', 'Your name', 'text', 'name', 'Full name')}
      {field('email', signup ? 'Email address' : 'Email or phone number', signup ? 'email' : 'text', signup ? 'email' : 'username', signup ? 'you@example.com' : 'Email or 10-digit phone')}
      {signup && field('phone', 'Phone number', 'tel', 'tel-national', '10 digits, no spaces')}
      {field('password', 'Password', 'password', signup ? 'new-password' : 'current-password', signup ? '8–128 characters, with a letter and number' : 'Your password')}
      {signup && field('confirm', 'Confirm password', 'password', 'new-password', 'Re-enter your password')}
      {message && <p role="alert" className="rounded-lg bg-red-50 p-3 text-red-800">{message}</p>}
      <button disabled={disabled} className="rounded-full bg-rose-700 py-3 font-semibold text-white enabled:hover:bg-rose-800 disabled:cursor-not-allowed disabled:bg-stone-300 disabled:text-stone-600">
        {busy ? 'Please wait…' : signup ? 'Create account' : 'Log in'}
      </button>
    </form>
    <p className="text-center">{signup ? 'Already a member?' : 'New here?'} <Link className="text-rose-700 underline" to={signup ? '/login' : '/signup'}>{signup ? 'Log in' : 'Sign up'}</Link></p>
  </section>
}
