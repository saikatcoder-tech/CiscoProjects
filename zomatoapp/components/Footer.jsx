import { Link } from 'react-router-dom'

export default function Footer({ user }) {
  return (
    <footer className="flex flex-col items-center gap-4 bg-stone-100 px-4 py-10 text-sm text-stone-600">
        <Link className="text-2xl font-black italic tracking-tighter text-rose-700" to="/">zomato.</Link>
      <p>Independent food discovery demo</p>
      <nav className="flex divide-x divide-stone-300 font-medium" aria-label="Footer navigation">
        {user ? <>
        <Link className="px-4 hover:underline" to="/">Discover</Link>
        <Link className="px-4 hover:underline" to="/food">Browse food</Link>
        </> : <>
        <Link className="px-4 hover:underline" to="/signup">Sign up</Link>
        <Link className="px-4 hover:underline" to="/login">Log in</Link>
        </>}
      </nav>
    </footer>
  )
}
