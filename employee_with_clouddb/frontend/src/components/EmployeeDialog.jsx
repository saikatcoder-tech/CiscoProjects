import { useEffect, useRef, useState } from 'react'
import Icon from './Icon'

export default function EmployeeDialog({ mode, employee, onClose, onSubmit }) {
  const dialog = useRef(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const deleting = mode === 'delete'
  const title = { add: 'Add employee', edit: 'Edit employee', delete: 'Delete employee' }[mode]

  useEffect(() => {
    const popup = dialog.current
    popup.showModal()
    return () => popup.close()
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    // Read the form once and send blank optional fields as null for FastAPI.
    const form = new FormData(event.currentTarget)
    const read = (name) => String(form.get(name) ?? '').trim()
    const data = deleting ? null : {
      first_name: read('first_name'),
      last_name: read('last_name'),
      email: read('email'),
      department: read('department') || null,
      salary: read('salary') || null,
      hire_date: read('hire_date') || null,
    }

    if (data && (!data.first_name || !data.last_name)) {
      setError('Enter both a first name and a last name.')
      return
    }

    setSaving(true)
    try {
      await onSubmit(data)
    } catch (requestError) {
      setError(`Could not ${mode} employee. ${requestError.message}`)
      setSaving(false)
    }
  }

  return (
    <dialog ref={dialog} aria-labelledby="dialog-title" aria-describedby="dialog-description"
      onCancel={(event) => {
        event.preventDefault()
        if (!saving) onClose()
      }}>
      <div className="dialog-heading">
        <span className={`tile-icon ${deleting ? 'danger-icon' : ''}`}>
          <Icon name={deleting ? 'trash' : mode === 'edit' ? 'edit' : 'people'} />
        </span>
        <button type="button" className="icon-button" aria-label="Close dialog" disabled={saving}
          onClick={onClose}><Icon name="close" /></button>
      </div>
      <h2 id="dialog-title">{title}</h2>
      <p id="dialog-description" className="muted">
        {deleting
          ? <>Remove <strong>{employee.first_name} {employee.last_name}</strong> from the directory? This cannot be undone.</>
          : 'First name, last name, and email are required.'}
      </p>

      <form onSubmit={handleSubmit}>
        {!deleting && (
          <fieldset className="form-grid" disabled={saving}>
            <label>First name<input name="first_name" autoFocus required defaultValue={employee?.first_name} /></label>
            <label>Last name<input name="last_name" required defaultValue={employee?.last_name} /></label>
            <label className="full-width">Email<input type="email" name="email" required defaultValue={employee?.email} /></label>
            <label className="full-width">Department<input name="department" defaultValue={employee?.department ?? ''} /></label>
            <label>Salary<input type="number" step="any" name="salary" defaultValue={employee?.salary ?? ''} /></label>
            <label>Hire date<input type="date" name="hire_date" defaultValue={employee?.hire_date ?? ''} /></label>
          </fieldset>
        )}
        {error && <p className="error-message" role="alert">{error}</p>}
        <div className="dialog-actions">
          <button type="button" className="button secondary" autoFocus={deleting}
            onClick={onClose} disabled={saving}>Cancel</button>
          <button className={`button ${deleting ? 'danger' : 'primary'}`} disabled={saving}>
            {saving ? (deleting ? 'Deleting…' : 'Saving…') : deleting || mode === 'add' ? title : 'Save changes'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
