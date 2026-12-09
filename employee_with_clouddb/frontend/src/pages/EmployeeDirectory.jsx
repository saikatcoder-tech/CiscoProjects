import axios from 'axios'
import { useEffect, useRef, useState } from 'react'

// Use one base URL for all employee requests. Search IDs must be positive whole numbers.
const employeeUrl = '/api/employees'
const employeeIdPattern = /^[0-9]*[1-9][0-9]*$/

// Keep repeated Tailwind classes here so matching controls share the same styles.
const heading = 'text-[22px] leading-[1.2] font-bold tracking-[-.035em]'
const button = 'inline-flex min-h-[42px] items-center justify-center gap-[7px] rounded-[9px] border px-[15px] py-[9px] font-[650] whitespace-nowrap'
const primary = `${button} border-transparent bg-field-green text-white enabled:hover:bg-[#174c33]`
const secondary = `${button} border-[#cdd8ce] bg-white text-[#26352a] enabled:hover:bg-light-green`
const danger = `${button} border-transparent bg-danger text-white enabled:hover:bg-[#801e28]`
const iconButton = 'inline-grid size-9 place-items-center rounded-[8px] text-muted'
const tile = 'inline-grid size-[42px] shrink-0 place-items-center rounded-[13px]'
const stat = 'flex items-center gap-[13px] rounded-[14px] border border-line bg-white p-4 [@media(max-width:620px)]:gap-2 [@media(max-width:620px)]:p-[11px]'
const statIcon = `${tile} [@media(max-width:620px)]:size-8 [@media(max-width:620px)]:rounded-[9px]`
const message = 'rounded-[8px] px-3 py-[9px] text-[14px]'
const directoryMessage = 'mx-[22px] mb-3 [@media(max-width:620px)]:mx-4'
const errorMessage = `${message} bg-[#fcecee] text-[#8a2130]`
const textButton = 'inline-flex items-center gap-[5px] font-bold text-field-green enabled:hover:underline'
const empty = 'grid justify-items-center gap-[7px] border-t border-[#edf0eb] px-5 py-[42px] text-center'
const formLabel = 'grid min-w-0 gap-[5px] text-[13px] font-[650]'
const formInput = 'min-h-10 w-full min-w-0 rounded-[8px] border border-[#cdd8ce] bg-white px-[9px] py-[7px] text-[15px] font-normal'
const avatarColors = [
  'bg-[#e4f2e6] text-[#24583f]',
  'bg-[#eeeafb] text-[#5d498c]',
  'bg-[#f9eddb] text-[#774719]',
]

// Turn an API error or a list of invalid fields into a message the page can show.
function requestError(error) {
  const detail = error.response?.data?.detail
  if (Array.isArray(detail)) {
    return detail.map(({ loc, msg }) => `${loc.at(-1)}: ${msg}`).join('; ')
  }
  if (typeof detail === 'string' && detail) return detail
  if (error.response) return `Request failed (HTTP ${error.response.status}).`
  return error.message
}

export default function EmployeeDirectory() {
  // State is what the page remembers: employees, search results, popup details, and messages.
  const [employees, setEmployees] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [loadAttempt, setLoadAttempt] = useState(0)
  const [idInput, setIdInput] = useState('')
  const [search, setSearch] = useState(null)
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [notice, setNotice] = useState('')
  const [dialog, setDialog] = useState(null)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const popup = useRef(null)

  // GET the employee list on page load or Retry. Cancel the request if the page closes.
  useEffect(() => {
    const controller = new AbortController()

    async function loadEmployees() {
      try {
        const response = await axios.get(employeeUrl, { signal: controller.signal })
        if (!controller.signal.aborted) setEmployees(response.data)
      } catch (error) {
        if (!controller.signal.aborted) setLoadError(`Could not load employees. ${requestError(error)}`)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    loadEmployees()
    return () => controller.abort()
  }, [loadAttempt])

  // Open the browser's modal after React adds the dialog to the page.
  useEffect(() => {
    if (!dialog) return
    const element = popup.current
    element.showModal()
    return () => element.close()
  }, [dialog])

  // Changing loadAttempt tells the loading effect to run again.
  function retryLoad() {
    setLoading(true)
    setLoadError('')
    setLoadAttempt(loadAttempt + 1)
  }

  // Clear the search and show the full list again without another request.
  function clearSearch() {
    setIdInput('')
    setSearch(null)
    setSearchError('')
  }

  // GET one employee by ID. A 404 means the ID was not found.
  async function searchEmployee(event) {
    event.preventDefault()
    const id = idInput.trim()
    if (!employeeIdPattern.test(id)) {
      setSearchError('Enter a positive whole-number employee ID.')
      return
    }

    setSearching(true)
    setSearchError('')
    setNotice('')
    try {
      const response = await axios.get(`${employeeUrl}/${id}`)
      setSearch({ id, employee: response.data })
    } catch (error) {
      if (error.response?.status === 404) {
        setSearch({ id, employee: null })
      } else {
        setSearchError(`Could not search employees. ${requestError(error)}`)
      }
    } finally {
      setSearching(false)
    }
  }

  // Choose which popup to show and clear any error from the last popup.
  function openDialog(mode, employee) {
    setSaveError('')
    setDialog({ mode, employee })
  }

  // Submit the popup. Update the list only after the API confirms the change.
  async function saveEmployee(event) {
    event.preventDefault()
    setSaveError('')
    const { mode, employee } = dialog
    let data

    // Add and edit read the form fields. Delete only needs the selected employee's ID.
    if (mode !== 'delete') {
      const form = new FormData(event.currentTarget)
      data = {
        first_name: form.get('first_name').trim(),
        last_name: form.get('last_name').trim(),
        email: form.get('email').trim(),
        department: form.get('department').trim() || null,
        salary: form.get('salary').trim() || null,
        hire_date: form.get('hire_date') || null,
      }

      if (!data.first_name || !data.last_name) {
        setSaveError('Enter both a first name and a last name.')
        return
      }
    }

    setSaving(true)
    try {
      if (mode === 'add') {
        // POST creates an employee. The API returns the record with its new ID.
        const response = await axios.post(employeeUrl, data)
        setEmployees((current) => [...current, response.data])
        clearSearch()
        setNotice('Employee added.')
      } else if (mode === 'edit') {
        // PUT saves the edits. Use the returned record in both the list and the search result.
        const response = await axios.put(`${employeeUrl}/${employee.employee_id}`, data)
        const updated = response.data
        setEmployees((current) => {
          if (!current.some((record) => record.employee_id === updated.employee_id)) {
            return [...current, updated]
          }
          return current.map((record) => record.employee_id === updated.employee_id ? updated : record)
        })
        if (search) setSearch({ ...search, employee: updated })
        setNotice('Employee updated.')
      } else {
        // DELETE removes the employee by ID, then we remove that row from the list.
        await axios.delete(`${employeeUrl}/${employee.employee_id}`)
        setEmployees((current) => current.filter((record) => record.employee_id !== employee.employee_id))
        if (search) clearSearch()
        setNotice('Employee deleted.')
      }
      setDialog(null)
    } catch (error) {
      setSaveError(`Could not ${mode} employee. ${requestError(error)}`)
    } finally {
      setSaving(false)
    }
  }

  // Work out which rows, department count, and popup labels to show.
  let visibleEmployees = employees
  if (search) visibleEmployees = search.employee ? [search.employee] : []

  const departments = new Set(employees.map((employee) => employee.department?.trim()).filter(Boolean))
  const busy = loading || searching
  const mode = dialog?.mode
  const selectedEmployee = dialog?.employee
  const deleting = mode === 'delete'
  const dialogTitle = { add: 'Add employee', edit: 'Edit employee', delete: 'Delete employee' }[mode]

  return (
    <>
      {/* Page title and the button that opens the add form. */}
      <section aria-labelledby="page-title"
        className="flex items-end justify-between gap-5 pt-[62px] pb-7 [@media(max-width:620px)]:flex-col [@media(max-width:620px)]:items-start [@media(max-width:620px)]:pt-9">
        <div>
          <p className="flex items-center gap-2 text-[11px] font-[750] tracking-[.15em] text-field-green">
            <span className="size-1.5 rounded-full bg-[#59886a]" /> PEOPLE OPERATIONS
          </p>
          <h1 id="page-title" className="mt-[11px] mb-2.5 text-[clamp(35px,6vw,62px)] leading-[1.08] font-bold tracking-[-.065em]">
            Employee Records<span className="text-field-green">.</span>
          </h1>
          <p className="text-muted">A single place to find and manage your team.</p>
        </div>
        <button className={primary} type="button" disabled={busy} onClick={() => openDialog('add')}>
          <Icon name="plus" size={18} /> Add employee
        </button>
      </section>

      {/* Summary cards count the full directory, not just the search result. */}
      <div className="mb-[22px] grid grid-cols-2 gap-3.5">
        <div className={stat}>
          <span className={`${statIcon} bg-light-green text-field-green`}><Icon name="people" /></span>
          <div>
            <p className="text-[13px] text-muted">Total employees</p>
            <strong className="text-[24px] leading-[1.2] tabular-nums">{loading || loadError ? '—' : employees.length}</strong>
          </div>
        </div>
        <div className={stat}>
          <span className={`${statIcon} bg-[#f1edf9] text-[#65538b]`}><Icon name="building" /></span>
          <div>
            <p className="text-[13px] text-muted">Departments</p>
            <strong className="text-[24px] leading-[1.2] tabular-nums">{loading || loadError ? '—' : departments.size}</strong>
          </div>
        </div>
      </div>

      <section aria-labelledby="directory-title" className="rounded-[16px] border border-line bg-white shadow-[0_5px_16px_#20382a08]">
        {/* Directory heading and the search form for an exact employee ID. */}
        <div className="flex items-center justify-between gap-4 p-[22px] [@media(max-width:620px)]:flex-col [@media(max-width:620px)]:items-stretch [@media(max-width:620px)]:p-4">
          <div>
            <h2 id="directory-title" className={heading}>{search ? 'Search result' : 'All employees'}</h2>
            <p className="mt-1 text-[14px] text-muted">
              {search ? `Looking up employee #${search.id}` : 'Browse employee records or look up an exact ID.'}
            </p>
          </div>
          <form className="flex gap-2" onSubmit={searchEmployee} role="search" aria-label="Employee lookup">
            <div className="flex items-center gap-2 rounded-[9px] border border-[#cdd8ce] px-[11px] text-muted focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-[#2b7955] [@media(max-width:620px)]:min-w-0 [@media(max-width:620px)]:flex-1 [&>svg]:shrink-0">
              <Icon name="search" size={17} />
              <input aria-label="Employee ID" aria-invalid={!!searchError && !employeeIdPattern.test(idInput.trim())}
                aria-describedby={searchError ? 'search-error' : undefined} inputMode="numeric" placeholder="Employee ID"
                className="w-[125px] min-w-0 bg-transparent text-[#202922] outline-none placeholder:text-[#757575] [@media(max-width:620px)]:w-full"
                value={idInput} onChange={(event) => {
                  setIdInput(event.target.value)
                  setSearchError('')
                }} disabled={busy} />
            </div>
            <button className={secondary} disabled={busy}>{searching ? 'Searching…' : 'Search'}</button>
          </form>
        </div>

        {/* Show action results, request errors, and loading messages above the table. */}
        <div aria-live="polite">
          {notice && <p className={`${message} ${directoryMessage} bg-light-green text-[#21563a]`}>{notice}</p>}
        </div>
        {searchError && <p className={`${errorMessage} ${directoryMessage}`} id="search-error" role="alert">{searchError}</p>}
        {loadError && <div className={`${errorMessage} ${directoryMessage}`} role="alert">
          {loadError} <button className={textButton} disabled={busy} onClick={retryLoad}>Retry</button>
        </div>}

        {busy && <p className={`${empty} text-muted`} role="status">{searching ? 'Searching for employee…' : 'Loading employees…'}</p>}

        {/* Make one row per employee, with Edit and Delete buttons for that row. */}
        {!busy && visibleEmployees.length > 0 && (
          <div className="overflow-x-auto focus-visible:-outline-offset-2" role="region" aria-label="Employee table" tabIndex={0}>
            <table className="w-full min-w-[730px] border-collapse text-left [&_td]:p-3 [&_th]:p-3 [&_tr>:first-child]:pl-[22px] [&_tr>:last-child]:pr-[22px]">
              <thead className="bg-[#f2f5f0] text-[12px] text-[#4d5d52]">
                <tr>
                  <th scope="col">Employee</th>
                  <th scope="col">ID</th>
                  <th scope="col">Department</th>
                  <th scope="col">Hire date</th>
                  <th scope="col">Salary</th>
                  <th scope="col" className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="text-[14px] [&>tr:not(:last-child)>td]:border-b [&>tr>td]:border-[#edf0eb]">
                {visibleEmployees.map((employee) => {
                  const id = employee.employee_id
                  const name = `${employee.first_name} ${employee.last_name}`

                  return (
                    <tr key={id} className="hover:bg-[#fafbf8]">
                      <td>
                        <div className="flex items-center gap-2.5 wrap-anywhere">
                          <span className={`grid size-9 shrink-0 place-content-center rounded-full text-[12px] font-[750] uppercase ${avatarColors[id % 3]}`} aria-hidden="true">
                            {employee.first_name[0]}{employee.last_name[0]}
                          </span>
                          <div>
                            <strong>{name}</strong>
                            <span className="block text-[12px] text-muted">{employee.email}</span>
                          </div>
                        </div>
                      </td>
                      <td className="text-muted tabular-nums">#{id}</td>
                      <td>{employee.department ? (
                        <span className="inline-block rounded-[20px] bg-[#ebf3eb] px-[9px] py-[3px] text-[12px] wrap-anywhere text-[#315b42]">
                          {employee.department}
                        </span>
                      ) : '—'}</td>
                      <td>{employee.hire_date || '—'}</td>
                      <td className="tabular-nums">{employee.salary ?? '—'}</td>
                      <td>
                        <div className="flex justify-end gap-1">
                          <button type="button" className={`${iconButton} enabled:hover:bg-light-green`}
                            aria-label={`Edit ${name}`} title="Edit" onClick={() => openDialog('edit', employee)}>
                            <Icon name="edit" size={17} />
                          </button>
                          <button type="button" className={`${iconButton} enabled:hover:bg-[#fbe8ea] enabled:hover:text-danger`}
                            aria-label={`Delete ${name}`} title="Delete" onClick={() => openDialog('delete', employee)}>
                            <Icon name="trash" size={17} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Explain why there are no rows: an empty directory or an ID with no match. */}
        {!busy && visibleEmployees.length === 0 && (search || !loadError) && (
          <div className={empty}>
            <span className={`${tile} bg-light-green text-field-green`}><Icon name={search ? 'search' : 'people'} /></span>
            <h3 className="text-[1.17em] font-bold">{search ? 'Employee not found' : 'No employees yet'}</h3>
            <p className="text-muted">{search ? `No employee has ID #${search.id}.` : 'Add your first employee to start building your directory.'}</p>
          </div>
        )}

        {/* Count the visible rows and offer a way back to the full list after searching. */}
        <div className="flex min-h-[49px] items-center justify-between gap-3 border-t border-line px-[22px] py-2.5 text-[13px] text-muted [@media(max-width:620px)]:px-4">
          <span>{!busy && (search || !loadError) ? `${visibleEmployees.length} ${visibleEmployees.length === 1 ? 'employee' : 'employees'} shown` : ''}</span>
          {search && <button className={textButton} disabled={busy} onClick={clearSearch}>
            Show all employees <Icon name="arrow" size={16} />
          </button>}
        </div>
      </section>

      {/* One popup shows a form for add/edit or a confirmation for delete. */}
      {dialog && (
        <dialog ref={popup} aria-labelledby="dialog-title" aria-describedby="dialog-description"
          className="m-auto max-h-[calc(100%-32px)] w-[calc(100%-32px)] max-w-[490px] rounded-[17px] border border-line bg-white p-[23px] text-inherit shadow-[0_20px_70px_#16241c30] backdrop:bg-[#16241c80]"
          onCancel={(event) => {
            event.preventDefault()
            if (!saving) setDialog(null)
          }}>
          <div className="mb-3 flex items-start justify-between">
            <span className={`${tile} ${deleting ? 'bg-[#fbe8ea] text-danger' : 'bg-light-green text-field-green'}`}>
              <Icon name={deleting ? 'trash' : mode === 'edit' ? 'edit' : 'people'} />
            </span>
            <button type="button" className={`${iconButton} enabled:hover:bg-light-green`} aria-label="Close dialog"
              onClick={() => setDialog(null)} disabled={saving}><Icon name="close" /></button>
          </div>
          <h2 id="dialog-title" className={heading}>{dialogTitle}</h2>
          <p id="dialog-description" className="mt-1.5 mb-[18px] text-muted">
            {deleting
              ? <>Remove <strong>{selectedEmployee.first_name} {selectedEmployee.last_name}</strong> from the directory? This cannot be undone.</>
              : 'First name, last name, and email are required.'}
          </p>

          <form onSubmit={saveEmployee}>
            {/* Edit fills the fields from the selected employee; Add starts blank. */}
            {!deleting && (
              <fieldset className="grid min-w-0 grid-cols-2 gap-3 [@media(max-width:380px)]:grid-cols-1" disabled={saving}>
                <label className={formLabel}>First name
                  <input className={formInput} name="first_name" autoFocus required defaultValue={selectedEmployee?.first_name} />
                </label>
                <label className={formLabel}>Last name
                  <input className={formInput} name="last_name" required defaultValue={selectedEmployee?.last_name} />
                </label>
                <label className={`${formLabel} col-span-full`}>Email
                  <input className={formInput} type="email" name="email" required defaultValue={selectedEmployee?.email} />
                </label>
                <label className={`${formLabel} col-span-full`}>Department
                  <input className={formInput} name="department" defaultValue={selectedEmployee?.department ?? ''} />
                </label>
                <label className={formLabel}>Salary
                  <input className={formInput} type="number" step="any" name="salary" defaultValue={selectedEmployee?.salary ?? ''} />
                </label>
                <label className={formLabel}>Hire date
                  <input className={formInput} type="date" name="hire_date" defaultValue={selectedEmployee?.hire_date ?? ''} />
                </label>
              </fieldset>
            )}
            {saveError && <p className={`${errorMessage} mt-3`} role="alert">{saveError}</p>}
            <div className="mt-[18px] flex justify-end gap-2">
              <button type="button" className={secondary} autoFocus={deleting}
                onClick={() => setDialog(null)} disabled={saving}>Cancel</button>
              <button className={deleting ? danger : primary} disabled={saving}>
                {saving ? (deleting ? 'Deleting…' : 'Saving…') : mode === 'edit' ? 'Save changes' : dialogTitle}
              </button>
            </div>
          </form>
        </dialog>
      )}
    </>
  )
}

// Each SVG path draws one of the small icons used on this page.
const iconPaths = {
  people: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75',
  plus: 'M12 5v14M5 12h14',
  search: 'M19 11a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm2 10-4.35-4.35',
  edit: 'm14 6 4 4M4 20l4-.8L20 7a2.8 2.8 0 0 0-4-4L4.8 16 4 20Z',
  trash: 'M3 6h18M9 6V3h6v3M19 6l-1 15H6L5 6m5 4v7m4-7v7',
  close: 'm6 6 12 12M18 6 6 18',
  building: 'M3 21h18M5 21V7h6m0 14V3h8v18M8 10v1m0 3v1m7-8v1m0 3v1m0 3v1',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
}

// Draw the requested icon at the given size and inherit the surrounding text color.
function Icon({ name, size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={iconPaths[name]} />
    </svg>
  )
}
