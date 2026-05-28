import React from 'react'
import Nodes from './pages/Nodes'

export default function App() {
  return (
    <div className="app">
      <header className="header">
        <h1>Linux Fleet Manager</h1>
      </header>
      <main>
        <Nodes />
      </main>
    </div>
  )
}
