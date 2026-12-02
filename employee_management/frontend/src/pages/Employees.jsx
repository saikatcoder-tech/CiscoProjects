import { useEffect, useState } from 'react'
import axios from 'axios'
import { Link } from 'react-router'

export default function Employees() {
  const [employees, setEmployees] = useState(null)
  const [error, setError] = useState('')
  const [deleting, setDeleting] = useState(null)

  useEffect(() => {
    axios.get('/api/employees')
      .then((response) => setEmployees(response.data))
      .catch(() => setError('Could not load employees. Check that FastAPI is running.'))
  }, [])

  async function handleDelete(employee) {
    if (!window.confirm(`Delete ${employee.name}? This cannot be undone.`)) return
    setDeleting(employee.id)
    setError('')
    try {
      await axios.delete(`/api/employees/${employee.id}`)
      setEmployees((current) => current.filter((item) => item.id !== employee.id))
    } catch {
      setError(`Could not delete ${employee.name}. Refresh the directory and try again.`)
    } finally {
      setDeleting(null)
    }
  }

  return (
    <div>
      <p className="eyebrow">People operations / Directory</p>
      <div className="heading">
        <h1>Employee directory</h1>
        <Link className="button primary" to="/employees/add">+ Add employee</Link>
      </div>
      {error && <p className="notice" role="alert">{error}</p>}
      {employees === null && !error && <p role="status">Loading employees...</p>}
      {employees?.length === 0 && <p className="panel">No employees yet. Add your first employee to start the directory.</p>}
      {employees?.length > 0 && <div className="table-wrap">
      <table>
        <caption>{employees.length} employee{employees.length !== 1 && 's'}</caption>
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Role</th>
            <th>Department</th>
            <th>Salary</th>
            <th>Location</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {employees.map((employee) => (
            <tr key={employee.id}>
              <td>{employee.id}</td>
              <th scope="row">{employee.name}</th>
              <td>{employee.role}</td>
              <td>{employee.department}</td>
              <td>{employee.salary}</td>
              <td>{employee.location}</td>
              <td><div className="row-actions">
                <Link to={`/employees/${employee.id}/edit`} aria-label={`Edit ${employee.name}`}>Edit</Link>
                <button className="delete" disabled={deleting !== null} onClick={() => handleDelete(employee)} aria-label={`Delete ${employee.name}`}>
                  {deleting === employee.id ? 'Deleting...' : 'Delete'}
                </button>
              </div></td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>}
    </div>
  )
}