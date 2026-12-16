import { useRef, useState } from 'react'
import { ChevronRight, House, Search, Settings2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { LocalDialog } from '../../components/LocalDialog'
import { modules } from './modules'

const destinations = [
  { id: '', name: 'Overview', description: 'Ask a question or start a task', icon: House },
  ...modules,
  { id: 'settings', name: 'Settings', description: 'Manage the local workspace', icon: Settings2 },
]

function destination(id: string) { return id ? `/workspace/${id}` : '/workspace' }

export function WorkspaceSearch({ onClose }: { onClose: () => void }) {
  const [query, setQuery] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()
  const terms = query.toLowerCase().trim().split(/\s+/)
  const results = destinations.filter(({ name, description }) =>
    terms.every((term) => `${name} ${description}`.toLowerCase().includes(term)))
  return <LocalDialog title="Search workspace" onClose={onClose} initialFocus={input}>
    <form className="workspace-search" onSubmit={(event) => {
      event.preventDefault()
      if (results[0]) { onClose(); navigate(destination(results[0].id)) }
    }}>
      <label><Search size={18} aria-hidden /><input ref={input} type="search" value={query}
        onChange={(event) => setQuery(event.target.value)} placeholder="Find a workspace tool…" aria-label="Find a workspace tool" /></label>
      <ul aria-label="Matching tools">
        {results.map(({ id, name, description, icon: Icon }) => <li key={id}>
          <Link to={destination(id)} onClick={onClose}><Icon size={17} aria-hidden /><span><strong>{name}</strong>
            <small>{description}</small></span><ChevronRight size={15} aria-hidden /></Link>
        </li>)}
      </ul>
      {!results.length && <p role="status">No workspace tools match your search.</p>}
      <p className="workspace-search-footer"><kbd>Enter</kbd> opens the first match</p>
    </form>
  </LocalDialog>
}
