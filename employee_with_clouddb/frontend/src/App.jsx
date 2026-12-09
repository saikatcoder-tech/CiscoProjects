import { Navigate, Route, Routes } from 'react-router-dom'
import EmployeeDirectory from './pages/EmployeeDirectory.jsx'

// Use the same width and side margins for the header, page, and footer.
const pageWidth = 'mx-auto w-[calc(100%-48px)] max-w-[1120px] [@media(max-width:620px)]:w-[calc(100%-28px)]'

export default function App() {
  return (
    <>
      {/* Shared header: stays visible when the route changes. */}
      <header className="border-b border-line bg-white">
        <div className={`${pageWidth} flex min-h-[68px] items-center justify-between gap-3`}>
          <div className="flex items-center gap-[10px] text-[19px] font-[750] tracking-[-.04em]">
            <span className="inline-grid size-9 shrink-0 place-items-center rounded-[11px] bg-field-green text-white">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
              </svg>
            </span>
            Fieldwork
          </div>
          <span className="text-[13px] text-muted">People workspace</span>
        </div>
      </header>

      {/* Show the directory at / and send unknown URLs back there. */}
      <main className={pageWidth}>
        <Routes>
          <Route path="/" element={<EmployeeDirectory />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      {/* Shared footer: sits below whichever page the router shows. */}
      <footer className={`${pageWidth} flex items-center gap-[9px] pt-[23px] pb-8 text-[11px] font-[750] tracking-[.15em] text-muted`}>
        FIELDWORK <span className="size-1 rounded-full bg-[#59886a]" /> EMPLOYEE DIRECTORY
      </footer>
    </>
  )
}
