export type MascotState = 'sleeping' | 'waking' | 'idle' | 'greeting' | 'exploring' | 'observing' | 'moving' | 'guiding' | 'dragging' | 'returning' | 'settling' | 'tumbling' | 'stretching' | 'playful' | 'hovering' | 'attending' | 'thinking' | 'working' | 'awaiting_approval' | 'success' | 'error' | 'hidden'

export type AgentVisualEvent =
  | { type: 'agent.started' | 'agent.planning' | 'approval.required' | 'verification.succeeded' | 'agent.completed'; runId: string }
  | { type: 'tool.started'; runId: string; toolName: string }
  | { type: 'agent.failed'; runId: string; message: string }

type Event = 'enable' | 'disable' | 'wake' | 'greet' | 'idle' | 'sleep' | 'move' | 'guide' | 'drag' | 'return' | 'explore' | 'observe' | 'settle' | 'tumble' | 'stretch' | 'play' | 'hover' | 'attend'

export function mascotReducer(state: MascotState, event: Event): MascotState {
  if (event === 'disable') return 'hidden'
  if (event === 'enable') return state === 'hidden' ? 'sleeping' : state
  if (state === 'hidden') return state
  switch (event) {
    case 'wake': return state === 'sleeping' ? 'waking' : state
    case 'greet': return state === 'waking' ? 'greeting' : state
    case 'sleep': return state === 'idle' || state === 'greeting' || state === 'returning' ? 'sleeping' : state
    case 'idle': return 'idle'
    case 'explore': return ['waking', 'idle', 'greeting'].includes(state) ? 'exploring' : state
    case 'observe': return state === 'exploring' || state === 'hovering' ? 'observing' : state
    case 'settle': return ['returning', 'tumbling', 'dragging'].includes(state) ? 'settling' : state
    case 'tumble': return state === 'dragging' ? 'tumbling' : state
    case 'stretch': return state === 'idle' || state === 'greeting' ? 'stretching' : state
    case 'play': return state === 'idle' || state === 'greeting' ? 'playful' : state
    case 'hover': return ['waking', 'idle', 'greeting'].includes(state) ? 'hovering' : state
    case 'attend': return state === 'idle' || state === 'greeting' ? 'attending' : state
    case 'move': return 'moving'
    case 'guide': return 'guiding'
    case 'drag': return 'dragging'
    case 'return': return 'returning'
  }
}
