const paths = {
  people: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75',
  plus: 'M12 5v14M5 12h14',
  search: 'M19 11a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm2 10-4.35-4.35',
  edit: 'm14 6 4 4M4 20l4-.8L20 7a2.8 2.8 0 0 0-4-4L4.8 16 4 20Z',
  trash: 'M3 6h18M9 6V3h6v3M19 6l-1 15H6L5 6m5 4v7m4-7v7',
  close: 'm6 6 12 12M18 6 6 18',
  building: 'M3 21h18M5 21V7h6m0 14V3h8v18M8 10v1m0 3v1m7-8v1m0 3v1m0 3v1',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
}

export default function Icon({ name, size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={paths[name]} />
    </svg>
  )
}
