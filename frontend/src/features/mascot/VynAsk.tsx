import { useState } from 'react'
import { useCommands } from '../../services/commands'
import { CommandResult } from '../workspace/CommandResult'

export function VynAsk() {
  const { selected, busy, canCancel, submit, cancel } = useCommands()
  const [question, setQuestion] = useState('')
  return <div className="guide-ask">
    <p>{selected ? `Local model · ${selected}` : 'No eligible local model is ready.'}</p>
    <form onSubmit={(event) => { event.preventDefault(); void submit(question, 'text') }}>
      <textarea aria-label="Question for VYN" placeholder="Ask a local question…" value={question}
        onChange={(event) => setQuestion(event.target.value)} maxLength={3200} rows={2} />
      {busy ? <button type="button" className="button button-outline" onClick={() => void cancel()} disabled={!canCancel}>Cancel</button>
        : <button className="button button-primary" type="submit" disabled={!selected || !question.trim()}>Ask locally</button>}
    </form>
    <CommandResult compact />
  </div>
}
