import Icon from './Icon'

export default function EmployeeTable({ employees, onEdit, onDelete }) {
  return (
    <div className="table-scroll" role="region" aria-label="Employee table" tabIndex={0}>
      <table>
        <thead>
          <tr>
            <th scope="col">Employee</th>
            <th scope="col">ID</th>
            <th scope="col">Department</th>
            <th scope="col">Hire date</th>
            <th scope="col">Salary</th>
            <th scope="col" className="actions-column">Actions</th>
          </tr>
        </thead>
        <tbody>
          {employees.map((employee) => {
            const { employee_id: id, first_name, last_name, email, department, hire_date, salary } = employee
            const name = `${first_name} ${last_name}`

            return (
              <tr key={id}>
                <td>
                  <div className="person">
                    <span className="avatar" data-tone={id % 3} aria-hidden="true">
                      {first_name[0]}{last_name[0]}
                    </span>
                    <div><strong>{name}</strong><span className="email">{email}</span></div>
                  </div>
                </td>
                <td><span className="employee-id">#{id}</span></td>
                <td>{department ? <span className="department">{department}</span> : '—'}</td>
                <td>{hire_date || '—'}</td>
                <td className="salary">{salary ?? '—'}</td>
                <td>
                  <div className="row-actions">
                    <button type="button" className="icon-button" aria-label={`Edit ${name}`} title="Edit"
                      onClick={() => onEdit(employee)}><Icon name="edit" size={17} /></button>
                    <button type="button" className="icon-button delete-action" aria-label={`Delete ${name}`} title="Delete"
                      onClick={() => onDelete(employee)}><Icon name="trash" size={17} /></button>
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
