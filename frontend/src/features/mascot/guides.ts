import { modules } from '../workspace/modules'

type GuideTarget = {
  id: string
  title: string
  description: string
  route: string
  availability: 'available' | 'planned'
}

export const guides: GuideTarget[] = [
  { id: 'launch', title: 'Launch workspace', description: 'Open the workspace to explore modules, settings and your local system.', route: '/', availability: 'available' },
  { id: 'modules', title: 'Workspace modules', description: 'Browse the modules planned for ACTOVYN. Select a module to see what it is designed to do.', route: '/workspace', availability: 'available' },
  { id: 'command', title: 'Command composer', description: 'Ask a question, extract action items, or run an eligible text tool with your local model.', route: '/workspace', availability: 'available' },
  { id: 'system', title: 'Local system', description: 'Check FastAPI connectivity and whether the dedicated Ollama service has an eligible installed model.', route: '/workspace', availability: 'available' },
  { id: 'settings', title: 'Settings', description: 'Manage VYN, motion preferences and your local system settings here.', route: '/workspace/settings', availability: 'available' },
  ...modules.map(({ id, name, description }) => ({
    id, title: name, description,
    route: ['documents','memory','github','architecture','meeting-flow'].includes(id) ? `/workspace/${id}` : '/workspace',
    availability: ['documents','memory','github','architecture','meeting-flow'].includes(id) ? 'available' as const : 'planned' as const,
  })),
]

export const findGuide = (id: string) => guides.find((target) => target.id === id)

export const targetSelector = (target: GuideTarget) => `[data-vyn-guide="${target.id}"]`
