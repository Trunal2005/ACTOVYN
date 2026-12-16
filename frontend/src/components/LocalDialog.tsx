import { useEffect, useRef, type ReactNode, type RefObject } from 'react'
import { X } from 'lucide-react'

export function LocalDialog({ title, children, onClose, initialFocus }: {
  title: string; children: ReactNode; onClose: () => void; initialFocus?: RefObject<HTMLElement | null>
}) {
  const ref = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = ref.current
    const previous = document.activeElement
    dialog?.showModal()
    initialFocus?.current?.focus()
    return () => {
      dialog?.close()
      if (previous instanceof HTMLElement && previous.isConnected) previous.focus()
    }
  }, [initialFocus])

  return <dialog ref={ref} className="local-dialog" aria-labelledby="dialog-title"
    onKeyDown={(event) => {
      if (event.key==='Escape') {
        event.preventDefault()
        event.stopPropagation()
        onClose()
      }
    }}
    onCancel={(event) => { event.preventDefault(); onClose() }}
    onClick={(event) => { if (event.target === event.currentTarget) onClose() }}>
    <div className="dialog-body">
      <button className="icon-button close-dialog" aria-label="Close dialog" onClick={onClose}><X size={20} /></button>
      <h2 id="dialog-title">{title}</h2>
      {children}
    </div>
  </dialog>
}
