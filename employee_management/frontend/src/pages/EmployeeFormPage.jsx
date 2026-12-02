import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import axios from 'axios'

export default function EmployeeFormPage() {
  const { id } = useParams()
  return <EmployeeForm key={id ?? 'new'} id={id} />
}

function EmployeeForm({ id }) {
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [record, setRecord] = useState(null)

  useEffect(() => {
    if (!id) return
    const controller = new AbortController()
    axios.get(`/api/employees/${id}`, { signal: controller.signal })
      .then(({ data }) => setRecord(data))
      .catch((error) => {
        if (!axios.isCancel(error)) setError(error.response?.status === 404
          ? 'Employee not found.' : 'Could not load this employee.')
      })
    return () => controller.abort()
  }, [id])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    const employee = Object.fromEntries(new FormData(event.currentTarget))
    setSaving(true)

    try {
      if (id) await axios.put(`/api/employees/${id}`, employee)
      else await axios.post('/api/employees', employee)
      navigate('/employees')
    } catch (error) {
      setError(error.response?.status === 404 ? 'This employee no longer exists.' : 'Could not save the employee. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="form-page">
      <Link className="back" to="/employees">&larr; Employee directory</Link>
      <p className="eyebrow">Employee record</p>
      <h1>{id ? 'Edit employee' : 'Add employee'}</h1>
      {error && <p className="notice" role="alert">{error}</p>}
      {id && !record ? (!error && <p role="status">Loading employee...</p>) : (
        <form className="panel" onSubmit={handleSubmit}>
          <div className="fields">
            <label>Full name<input name="name" defaultValue={record?.name} required /></label>
            <label>Role<input name="role" defaultValue={record?.role} required /></label>
            <label>Department<input name="department" defaultValue={record?.department} required /></label>
            <label>Salary<input name="salary" type="number" min="0" step="0.01" defaultValue={record?.salary} required /></label>
            <label>Location<input name="location" defaultValue={record?.location} required /></label>
          </div>
          <div className="actions">
            <button className="button primary" disabled={saving}>{saving ? 'Saving...' : 'Save employee'}</button>
            <Link className="button secondary" to="/employees">Cancel</Link>
          </div>
        </form>
      )}
    </section>
  )
}