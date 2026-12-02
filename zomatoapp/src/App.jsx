import { useEffect, useState } from 'react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { authRequest } from './auth'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'
import Home from '../pages/home'
import Food from '../pages/food'
import Login from '../pages/login'
import Signup from '../pages/signup'

export default function App() {
  const [user, setUser] = useState(undefined)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    authRequest('session').then(data => {
      if (active) setUser(data.user)
    }).catch(err => { if (active) setError(err.message) })
    return () => { active = false }
  }, [])

  async function logout() {
    try {
      await authRequest('logout', {})
      setError('')
      setUser(null)
    } catch (err) {
      setError(err.message)
    }
  }
  if (user === undefined) return <p className="p-8" role="status">{error || 'Checking your session…'} {error && <button className="underline" onClick={() => location.reload()}>Retry</button>}</p>
  const signupRedirect = <Navigate replace to="/signup" />
  return <div className="flex min-h-screen flex-col bg-orange-50 text-stone-900">
    <Navbar user={user} onLogout={logout} />
    <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
      <Routes>
        <Route path="/" element={user ? <Home /> : signupRedirect} />
        <Route path="/food" element={user ? <Food /> : signupRedirect} />
        <Route path="/login" element={user ? <Navigate replace to="/" /> : <Login onLogin={setUser} />} />
        <Route path="/signup" element={user ? <Navigate replace to="/" /> : <Signup />} />
        <Route path="*" element={<section><h1>Page not found</h1><Link className="underline" to="/">Back to Discover</Link></section>} />
      </Routes>
    </main>
    {error && <p role="alert" className="p-3 text-center text-red-700">{error}</p>}
    <Footer user={user} />
  </div>
}
