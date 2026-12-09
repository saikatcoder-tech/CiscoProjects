import { useEffect, useState } from 'react'
import { addEmployee, editEmployee, findEmployee, listEmployees, removeEmployee } from '../api/employees'
import EmployeeDialog from '../components/EmployeeDialog'
import EmployeeTable from '../components/EmployeeTable'
import Icon from '../components/Icon'

const isEmployeeId = (value) => /^[0-9]*[1-9][0-9]*$/.test(value)

export default function EmployeeDirectory() {
  const [employees, setEmployees] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [loadAttempt, setLoadAttempt] = useState(0)
  const [idInput, setIdInput] = useState('')
  const [search, setSearch] = useState(null)
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [dialog, setDialog] = useState(null)
  const [notice, setNotice] = useState('')

  // Load the full directory on arrival or retry; cancel an obsolete request.
  useEffect(() => {
    const controller = new AbortController()
    listEmployees(controller.signal)
      .then(setEmployees)
      .catch((error) => {
        if (!controller.signal.aborted) setLoadError(`Could not load employees. ${error.message}`)
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [loadAttempt])

  const visibleEmployees = search ? (search.employee ? [search.employee] : []) : employees
  const departments = new Set(employees.map(({ department }) => department?.trim()).filter(Boolean))
  const busy = loading || searching

  function clearSearch() {
    setIdInput('')
    setSearch(null)
    setSearchError('')
  }

  async function handleSearch(event) {
    event.preventDefault()
    const id = idInput.trim()
    if (!isEmployeeId(id)) {
      setSearchError('Enter a positive whole-number employee ID.')
      return
    }

    setSearching(true)
    setSearchError('')
    setNotice('')
    try {
      const employee = await findEmployee(id)
      setSearch({ id, employee })
    } catch (error) {
      setSearchError(`Could not search employees. ${error.message}`)
    } finally {
      setSearching(false)
    }
  }

  async function handleMutation(data) {
    const { mode, employee } = dialog
    if (mode === 'add') {
      const created = await addEmployee(data)
      setEmployees((current) => [...current, created])
      clearSearch()
      setNotice('Employee added.')
    } else if (mode === 'edit') {
      const updated = await editEmployee(employee.employee_id, data)
      // Apply the API's saved record to both the full list and the ID result.
      setEmployees((current) => current.some(({ employee_id }) => employee_id === updated.employee_id)
        ? current.map((record) => record.employee_id === updated.employee_id ? updated : record)
        : [...current, updated])
      if (search) setSearch({ ...search, employee: updated })
      setNotice('Employee updated.')
    } else {
      await removeEmployee(employee.employee_id)
      setEmployees((current) => current.filter(({ employee_id }) => employee_id !== employee.employee_id))
      if (search) clearSearch()
      setNotice('Employee deleted.')
    }
    setDialog(null)
  }

  function retryLoad() {
    setLoading(true)
    setLoadError('')
    setLoadAttempt((attempt) => attempt + 1)
  }

  return (
    <>
      <header className="site-header">
        <div className="shell header-content">
          <div className="brand"><span className="brand-mark"><Icon name="people" /></span> Fieldwork</div>
          <span className="header-label">People workspace</span>
        </div>
      </header>
      <main className="shell">
        <section className="intro" aria-labelledby="page-title">
          <div>
            <p className="eyebrow"><span /> PEOPLE OPERATIONS</p>
            <h1 id="page-title">Employee directory<span>.</span></h1>
            <p className="muted">A single place to find and manage your team.</p>
          </div>
          <button className="button primary" type="button" disabled={busy}
            onClick={() => setDialog({ mode: 'add' })}><Icon name="plus" size={18} /> Add employee</button>
        </section>

        <div className="stats">
          <div className="stat"><span className="tile-icon"><Icon name="people" /></span>
            <div><p className="muted">Total employees</p><strong>{loading || loadError ? '—' : employees.length}</strong></div>
          </div>
          <div className="stat"><span className="tile-icon building-icon"><Icon name="building" /></span>
            <div><p className="muted">Departments</p><strong>{loading || loadError ? '—' : departments.size}</strong></div>
          </div>
        </div>

        <section className="directory" aria-labelledby="directory-title">
          <div className="directory-head">
            <div>
              <h2 id="directory-title">{search ? 'Search result' : 'All employees'}</h2>
              <p className="muted">{search ? `Looking up employee #${search.id}` : 'Browse employee records or look up an exact ID.'}</p>
            </div>
            <form className="search-form" onSubmit={handleSearch} role="search" aria-label="Employee lookup">
              <div className="search-field">
                <Icon name="search" size={17} />
                <input aria-label="Employee ID" aria-invalid={!!searchError && !isEmployeeId(idInput.trim())}
                  aria-describedby={searchError ? 'search-error' : undefined} inputMode="numeric" placeholder="Employee ID"
                  value={idInput} onChange={(event) => { setIdInput(event.target.value); setSearchError('') }} disabled={busy} />
              </div>
              <button className="button secondary" disabled={busy}>{searching ? 'Searching…' : 'Search'}</button>
            </form>
          </div>

          <div className="feedback" aria-live="polite">
            {notice && <p className="success-message">{notice}</p>}
          </div>
          {searchError && <p className="error-message directory-error" id="search-error" role="alert">{searchError}</p>}
          {loadError && <div className="error-message directory-error" role="alert">
            {loadError} <button className="text-button" disabled={busy} onClick={retryLoad}>Retry</button>
          </div>}

          {(loading || searching) ? <p className="empty muted" role="status">{searching ? 'Searching for employee…' : 'Loading employees…'}</p>
            : visibleEmployees.length > 0 ? (
              <EmployeeTable employees={visibleEmployees}
                onEdit={(employee) => setDialog({ mode: 'edit', employee })}
                onDelete={(employee) => setDialog({ mode: 'delete', employee })} />
            ) : (search || !loadError) && (
              <div className="empty">
                <span className="tile-icon"><Icon name={search ? 'search' : 'people'} /></span>
                <h3>{search ? 'Employee not found' : 'No employees yet'}</h3>
                <p className="muted">{search ? `No employee has ID #${search.id}.` : 'Add your first employee to start building your directory.'}</p>
              </div>
            )}

          <div className="directory-footer">
            <span>{!busy && (search || !loadError) ? `${visibleEmployees.length} ${visibleEmployees.length === 1 ? 'employee' : 'employees'} shown` : ''}</span>
            {search && <button className="text-button" disabled={busy} onClick={clearSearch}>
              Show all employees <Icon name="arrow" size={16} />
            </button>}
          </div>
        </section>
        <footer className="site-footer">FIELDWORK <span /> EMPLOYEE DIRECTORY</footer>
      </main>
      {dialog && <EmployeeDialog mode={dialog.mode} employee={dialog.employee}
        onClose={() => setDialog(null)} onSubmit={handleMutation} />}
    </>
  )
}
