import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'

export default function Navbar({ user, onLogout }) {
  const [open, setOpen] = useState(false)
  return (
    <header className="relative z-10 bg-white text-gray-700 shadow-sm">
      <div className="relative mx-auto flex h-18 max-w-6xl items-center justify-between px-4">
        <Link className="text-3xl font-black italic tracking-tighter text-rose-700" to="/">zomato.</Link>
        <button className="rounded-full border border-gray-300 px-4 py-2 md:hidden" aria-controls="main-nav" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? 'Close' : 'Menu'}</button>
        <nav id="main-nav" className={`${open ? 'flex' : 'hidden'} absolute inset-x-0 top-full flex-col gap-5 bg-white p-5 shadow-sm md:static md:flex md:flex-row md:items-center md:gap-10 md:p-0 md:shadow-none`} aria-label="Main navigation" onClick={() => setOpen(false)}>
          {user ? <>
          <NavLink className="aria-[current=page]:text-rose-700" to="/">Discover</NavLink>
          <NavLink className="aria-[current=page]:text-rose-700" to="/food">Food</NavLink>
          <button onClick={onLogout} className="rounded-full border px-5 py-2">Log out</button>
          </> : <>
          <NavLink className="aria-[current=page]:text-rose-700" to="/login">Log in</NavLink>
          <NavLink className="rounded-full border border-rose-700 px-6 py-2 text-center text-rose-700 hover:bg-rose-50" to="/signup">Sign up</NavLink>
          </>}
        </nav>
      </div>
    </header>
  )
}
