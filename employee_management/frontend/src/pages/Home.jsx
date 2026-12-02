import { Link } from 'react-router'

export default function Home() {
  return (
    <section className="hero">
      <div>
        <p className="eyebrow">People operations / Workspace</p>
        <h1>Your team,<br />in one place.</h1>
        <p className="intro">Find a colleague, add a new hire, or keep employee details up to date.</p>
        <div className="actions">
          <Link className="button primary" to="/employees">View employees &rarr;</Link>
          <Link className="button secondary" to="/employees/add">Add employee</Link>
        </div>
      </div>
      <div className="file-art" aria-hidden="true">
        <div className="file-card"><small>PEOPLE DESK</small><strong>Team<br />directory.</strong><span>EMPLOYEE RECORDS</span></div>
      </div>
    </section>
  )
}