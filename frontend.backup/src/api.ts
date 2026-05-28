export async function getNodes() {
  const res = await fetch('/api/nodes/')
  if (!res.ok) throw new Error('Failed to fetch nodes')
  return res.json()
}

export async function runPlaybook(playbook: string, hosts: string[]) {
  const res = await fetch('/api/ansible/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ playbook, hosts })
  })
  const data = await res.json()
  if (!res.ok) throw new Error(JSON.stringify(data))
  return data
}

export async function getNode(id: number) {
  const res = await fetch(`/api/nodes/${id}`)
  if (!res.ok) throw new Error('Failed to fetch node')
  return res.json()
}

export async function updateNodeStatus(id: number, status: string) {
  const res = await fetch(`/api/nodes/${id}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status })
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(JSON.stringify(err))
  }
  return res.json()
}

export async function runPlaybookForNode(nodeId: number, playbook: string, extra_vars: any = {}) {
  const res = await fetch(`/api/nodes/${nodeId}/playbook`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ playbook, extra_vars })
  })
  const data = await res.json()
  if (!res.ok) throw new Error(JSON.stringify(data))
  return data
}

export async function getNodeRuns(nodeId: number) {
  const res = await fetch(`/api/nodes/${nodeId}/runs`)
  if (!res.ok) throw new Error('Failed to fetch runs')
  return res.json()
}

export async function getRun(runId: number) {
  const res = await fetch(`/api/nodes/runs/${runId}`)
  if (!res.ok) throw new Error('Failed to fetch run')
  return res.json()
}
