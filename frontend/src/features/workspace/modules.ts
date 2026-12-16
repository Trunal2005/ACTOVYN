import { AudioLines, BrainCircuit, Boxes, FileText, GitBranch, Monitor, Network, PenTool, Repeat2, Zap } from 'lucide-react'

export const modules = [
  { id: 'meeting-flow', name: 'MeetingFlow', icon: AudioLines, description: 'Turn meeting recordings and transcripts into structured decisions and tasks.' },
  { id: 'screen-coach', name: 'ScreenCoach', icon: Monitor, description: 'Get contextual guidance for an interface you are using.' },
  { id: 'github', name: 'GitHub Intelligence', icon: GitBranch, description: 'Inspect repository snapshots, Git history and public issue and pull request details.' },
  { id: 'architecture', name: 'Architecture Analyzer', icon: Network, description: 'Map component dependencies and understand how systems fit together.' },
  { id: 'action-agent', name: 'Action Agent', icon: Zap, description: 'Plan and carry out approved actions, then verify their outcome.' },
  { id: 'documents', name: 'Document Intelligence', icon: FileText, description: 'Extract and organize information from local documents.' },
  { id: 'memory', name: 'Intelligent Memory', icon: BrainCircuit, description: 'Keep relevant context available across workspace activities.' },
  { id: 'teach-once', name: 'Teach Once', icon: Repeat2, description: 'Save a workflow template and replay it with fresh inputs.' },
  { id: 'artifact-studio', name: 'Artifact Studio', icon: PenTool, description: 'Build and revise local artifacts, then export PDF, Office or text files.' },
  { id: 'smart-engine', name: 'Smart AI Engine', icon: Boxes, description: 'Route tasks to local models and deterministic tools.' },
] as const
