import { Link, NavLink, Route, Routes } from 'react-router'
import Home from './pages/Home.jsx'
import Employees from './pages/Employees.jsx'
import EmployeeFormPage from './pages/EmployeeFormPage.jsx'

export default function App() {
  return (
    <>
      <header>
        <div className="topbar">
          <Link className="brand" to="/"><span className="mark" aria-hidden="true">P</span> People Desk</Link>
          <nav aria-label="Main navigation">
            <NavLink to="/">Home</NavLink>
            <NavLink to="/employees" end>Employees</NavLink>
            <NavLink to="/employees/add">Add employee</NavLink>
          </nav>
        </div>
      </header>

      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/employees" element={<Employees />} />
          <Route path="/employees/add" element={<EmployeeFormPage key="add" />} />
          <Route path="/employees/:id/edit" element={<EmployeeFormPage key="edit" />} />
        </Routes>
      </main>

      <footer>
        People Desk <span>/</span> Employee management
      </footer>
    </>
  )
}