// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import { ActionAgent } from '../src/features/agent/ActionAgent'
import { SmartEngine } from '../src/features/agent/SmartEngine'
import { mergeEvents } from '../src/features/agent/client'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const capabilities = [
  { id:'meeting.issue_draft',name:'Meeting issue draft',required:['meeting'],optional:[],tools:['draft.save'],
    approval_required:true,direct_ready:true,model_ready:false },
  { id:'repository.impact_analysis',name:'Repository impact analysis',required:['repo','snapshot','source'],optional:[],
    tools:['repository.trace_static_imports'],approval_required:false,direct_ready:true,model_ready:false },
]
const diagnostics = {
  checked_at:'2026-12-15T10:00:00Z',active:0,awaiting_approval:0,active_limit:1,preview_limit:8,
  model:{ready:false,reachable:false,models:[]},workflows:capabilities,
  metrics:[{route:'direct',samples:0,completed:0,model_calls:0,median_active_ms:null,median_planning_ms:null}],
}

function stubEndpoints() {
  const mocks: Record<string,unknown> = {
    '/api/v1/agent/diagnostics':diagnostics, '/api/v1/agent/runs':[], '/api/v1/collections':[{id:'personal',name:'Personal'}],
    '/api/v1/repositories':[], '/api/v1/documents':[], '/api/v1/meetings':[],
  }
  vi.stubGlobal('fetch',vi.fn(async (url: string) => new Response(
    JSON.stringify(mocks[url.split('?')[0]] ?? null),{status:200,headers:{'Content-Type':'application/json'}},
  )))
}

it('changes required controls when the selected workflow or route changes', async () => {
  stubEndpoints()
  render(<MemoryRouter><ActionAgent /></MemoryRouter>)
  await screen.findByRole('option',{name:'Repository impact analysis'})
  expect(screen.getByLabelText('Meeting',{exact:true})).toBeTruthy()
  fireEvent.change(screen.getByLabelText('Workflow'),{target:{value:'repository.impact_analysis'}})
  expect(screen.queryByLabelText('Meeting',{exact:true})).toBeNull()
  expect(screen.getByLabelText('Exact file or symbol')).toBeTruthy()
  expect(screen.getByLabelText('Instruction')).toBeTruthy()
  fireEvent.change(screen.getByLabelText('Execution route'),{target:{value:'direct'}})
  expect(screen.queryByLabelText('Instruction')).toBeNull()
  expect((screen.getByRole('button',{name:'Run workflow'}) as HTMLButtonElement).disabled).toBe(true)
})

it('shows direct readiness and empty metrics when the real provider contract is degraded', async () => {
  stubEndpoints()
  render(<MemoryRouter><SmartEngine /></MemoryRouter>)
  expect(await screen.findByText('Model route unavailable · direct workflows available')).toBeTruthy()
  const metrics = screen.getByRole('region',{name:'Measured execution'})
  expect(within(metrics).getByText('No completed observations yet.')).toBeTruthy()
  fireEvent.click(screen.getByRole('button',{name:'Probe local runtime'}))
  expect(vi.mocked(fetch).mock.calls.filter(([url]) => String(url).endsWith('/diagnostics')).length).toBeGreaterThan(1)
})

it('requires an instruction and sources when experimental assisted reads are selected', async () => {
  stubEndpoints()
  render(<MemoryRouter><ActionAgent /></MemoryRouter>)
  await screen.findByRole('option',{name:'Repository impact analysis'})
  fireEvent.change(screen.getByLabelText('Workflow'),{target:{value:'repository.impact_analysis'}})
  fireEvent.change(screen.getByLabelText('Execution route'),{target:{value:'assisted'}})
  expect(screen.getByLabelText('Instruction')).toBeTruthy()
  expect((screen.getByRole('button',{name:'Run experimental read'}) as HTMLButtonElement).disabled).toBe(true)
})

it('merges replayed events by sequence without replacing the recorded event', () => {
  const first = {seq:1,status:'created',at:'t1',message:'Run accepted'}
  const second = {seq:2,status:'completed',at:'t2',message:'Verified output'}
  expect(mergeEvents([first],[second,{...first,message:'Duplicate'},second])).toEqual([first,second])
})
