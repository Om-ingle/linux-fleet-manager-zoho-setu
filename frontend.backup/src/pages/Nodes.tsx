import React, { useEffect, useState } from 'react'

type Node = {
  id: number
  hostname: string
  ip_address: string
  status: string
}

type NodeDetails = Node & {
  ssh_user?: string
  ssh_port?: number
  created_at?: string
  last_seen?: string
}

type PlaybookRun = {
  id: number
  playbook: string
  status: string
  created_at?: string
  started_at?: string
  finished_at?: string
  rc?: number | null
  stdout?: string | null
  stderr?: string | null
}

async function getNodes() {
  const res = await fetch('/api/nodes/')
  if (!res.ok) throw new Error('Failed to fetch nodes')
  return res.json() as Promise<Node[]>
}

async function getNode(id: number) {
  const res = await fetch(`/api/nodes/${id}`)
  if (!res.ok) throw new Error('Failed to fetch node')
  return res.json() as Promise<NodeDetails>
}

async function updateNodeStatus(id: number, status: string) {
  const res = await fetch(`/api/nodes/${id}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status })
  })
  if (!res.ok) throw new Error('Failed to update node status')
  return res.json() as Promise<Node>
}

async function runPlaybookForNode(nodeId: number, playbook: string, extra_vars: Record<string, unknown> = {}) {
  const res = await fetch(`/api/nodes/${nodeId}/playbook`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ playbook, extra_vars })
  })
  const data = await res.json()
  if (!res.ok) throw new Error(JSON.stringify(data))
  return data as { run_id: number }
}

async function getNodeRuns(nodeId: number) {
  const res = await fetch(`/api/nodes/${nodeId}/runs`)
  if (!res.ok) throw new Error('Failed to fetch runs')
  return res.json() as Promise<PlaybookRun[]>
}

async function getRun(runId: number) {
  const res = await fetch(`/api/nodes/runs/${runId}`)
  if (!res.ok) throw new Error('Failed to fetch run')
  return res.json()
}

export default function Nodes() {
  const [nodes, setNodes] = useState<Node[]>([])
  const [loading, setLoading] = useState(false)
  const [selected, setSelected] = useState<NodeDetails | null>(null)
  const [runs, setRuns] = useState<PlaybookRun[]>([])
  const [runsLoading, setRunsLoading] = useState(false)
  const [selectedRun, setSelectedRun] = useState<any | null>(null)
  const [isModalOpen, setIsModalOpen] = useState(false)

  useEffect(() => {
    setLoading(true)
    getNodes()
      .then((data: Node[]) => setNodes(data))
      .finally(() => setLoading(false))
  }, [])

  const handleRestart = async (node: Node) => {
    try {
      const resp = await runPlaybookForNode(node.id, 'restart_nginx.yml')
      if (selected && selected.id === node.id) {
        fetchRuns(node.id)
      }
      setSelectedRun({ id: resp.run_id, status: 'queued', playbook: 'restart_nginx.yml' })
      setIsModalOpen(true)
    } catch (err: any) {
      alert('Error queuing playbook: ' + String(err))
    }
  }

  const handleDetails = async (node: Node) => {
    try {
      const d = await getNode(node.id)
      setSelected(d)
      setIsModalOpen(true)
      setSelectedRun(null)
      fetchRuns(node.id)
    } catch (err: any) {
      alert('Error fetching details: ' + String(err))
    }
  }

  const fetchRuns = async (nodeId: number) => {
    setRunsLoading(true)
    try {
      const r = await getNodeRuns(nodeId)
      setRuns(r)
    } catch (err) {
      console.error(err)
      setRuns([])
    } finally {
      setRunsLoading(false)
    }
  }

  const setStatus = async (node: Node, status: string) => {
    try {
      const updated = await updateNodeStatus(node.id, status)
      setNodes((prev) => prev.map((p) => (p.id === updated.id ? updated : p)))
      if (selected && selected.id === updated.id) {
        setSelected({ ...selected, status: updated.status })
      }
    } catch (err: any) {
      alert('Error updating status: ' + String(err))
    }
  }

  const closeModal = () => {
    setIsModalOpen(false)
    setSelectedRun(null)
  }

  const openRun = async (runId: number) => {
    try {
      const details = await getRun(runId)
      setSelectedRun(details)
    } catch {
      alert('Failed to fetch run details')
    }
  }

  return (
    <div className="nodes">
      <div className="nodes__header">
        <div>
          <h2>Nodes</h2>
          <p>Manage fleet health, status, and playbook activity from one place.</p>
        </div>
      </div>
      {loading ? (
        <p>Loading...</p>
      ) : (
        <div className="table-card">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Host</th>
              <th>IP</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {nodes.map((n) => (
              <tr key={n.id}>
                <td>{n.id}</td>
                <td>{n.hostname}</td>
                <td>{n.ip_address}</td>
                <td>{n.status}</td>
                <td>
                  <button onClick={() => handleRestart(n)}>Restart nginx</button>
                  <button onClick={() => handleDetails(n)} style={{ marginLeft: 8 }}>Details</button>
                  <button onClick={() => setStatus(n, 'maintenance')} style={{ marginLeft: 8 }}>Set Maintenance</button>
                  <button onClick={() => setStatus(n, 'active')} style={{ marginLeft: 8 }}>Set Active</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}
      {isModalOpen && selected && (
        <div className="modal-overlay" onClick={closeModal}>
          <div className="modal" onClick={(event) => event.stopPropagation()}>
            <div className="modal__header">
              <div>
                <h3>{selected.hostname}</h3>
                <p>{selected.ip_address} · {selected.status}</p>
              </div>
              <button className="modal__close" onClick={closeModal}>Close</button>
            </div>

            <div className="detail-grid">
              <div className="detail-card">
                <span className="detail-label">Hostname</span>
                <strong>{selected.hostname}</strong>
              </div>
              <div className="detail-card">
                <span className="detail-label">IP Address</span>
                <strong>{selected.ip_address}</strong>
              </div>
              <div className="detail-card">
                <span className="detail-label">Status</span>
                <strong>{selected.status}</strong>
              </div>
              <div className="detail-card">
                <span className="detail-label">SSH</span>
                <strong>{selected.ssh_user || 'root'}:{selected.ssh_port || 22}</strong>
              </div>
            </div>

            <div className="link-row">
              <a href="http://localhost:9090/targets" target="_blank" rel="noreferrer">Prometheus Targets</a>
              <a href={`http://localhost:9090/graph?g0.expr=up{instance%3D%22${selected.ip_address}%3A9100%22}`} target="_blank" rel="noreferrer">Prometheus Graph</a>
              <a href="http://localhost:3001" target="_blank" rel="noreferrer">Grafana</a>
            </div>

            <div className="actions-row">
              <button onClick={() => handleRestart(selected)}>Restart nginx</button>
              <button onClick={() => setStatus(selected, 'maintenance')}>Set Maintenance</button>
              <button onClick={() => setStatus(selected, 'active')}>Set Active</button>
            </div>

            <section className="runs-panel">
              <div className="section-title">
                <h4>Playbook Runs</h4>
                <span>{runs.length} total</span>
              </div>

              {runsLoading ? (
                <p>Loading runs...</p>
              ) : runs.length === 0 ? (
                <p>No playbook runs recorded yet.</p>
              ) : (
                <div className="runs-list">
                  {runs.map((run) => (
                    <button key={run.id} className="run-row" onClick={() => openRun(run.id)}>
                      <div>
                        <strong>{run.playbook}</strong>
                        <span>Run #{run.id}</span>
                      </div>
                      <div className={`status-pill status-pill--${run.status}`}>
                        {run.status}
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </section>

            {selectedRun && (
              <section className="run-detail">
                <div className="section-title">
                  <h4>Run Details</h4>
                  <span>#{selectedRun.id}</span>
                </div>
                <div className="run-detail__meta">
                  <div><span>Playbook</span><strong>{selectedRun.playbook}</strong></div>
                  <div><span>Status</span><strong>{selectedRun.status}</strong></div>
                  <div><span>Return code</span><strong>{selectedRun.rc ?? 'pending'}</strong></div>
                </div>
                <div className="log-grid">
                  <div>
                    <span className="detail-label">Stdout</span>
                    <pre>{selectedRun.stdout || 'No stdout yet.'}</pre>
                  </div>
                  <div>
                    <span className="detail-label">Stderr</span>
                    <pre>{selectedRun.stderr || 'No stderr yet.'}</pre>
                  </div>
                </div>
              </section>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
