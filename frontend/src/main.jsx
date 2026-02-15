import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, Route, Routes, useNavigate, useParams } from 'react-router-dom'

function Home() {
  const [prompt, setPrompt] = useState('')
  const [files, setFiles] = useState([])
  const [opts, setOpts] = useState({ threshold: 0.35, fps_scan: 3, fps_refine: 10, gap_merge_s: 1, min_presence_s: 0.7, use_sam2: false })
  const nav = useNavigate()
  const submit = async () => {
    const fd = new FormData()
    files.forEach(f => fd.append('files', f))
    fd.append('prompt', prompt)
    Object.entries(opts).forEach(([k,v]) => fd.append(k, String(v)))
    const r = await fetch('/api/jobs', { method: 'POST', body: fd })
    const data = await r.json()
    if (!r.ok) return alert(data.detail || 'error')
    nav(`/jobs/${data.job_id}`)
  }
  return <div><h1>Video Segment Finder</h1><input type='file' multiple onChange={e=>setFiles([...e.target.files])} /><input placeholder='Prompt' value={prompt} onChange={e=>setPrompt(e.target.value)} />
    <button onClick={submit}>Crear job</button></div>
}

function JobDetail() {
  const { jobId } = useParams()
  const [job, setJob] = useState(null)
  const [results, setResults] = useState(null)
  useEffect(() => {
    let timer
    const poll = async () => {
      const j = await (await fetch(`/api/jobs/${jobId}`)).json(); setJob(j)
      const r = await (await fetch(`/api/jobs/${jobId}/results`)).json(); setResults(r)
      if (!['done','failed','partial'].includes(j.status)) timer = setTimeout(poll, 2000)
    }
    poll(); return ()=>clearTimeout(timer)
  }, [jobId])
  if (!job || !results) return <div>Cargando...</div>
  return <div><Link to='/'>Inicio</Link><h2>Job {jobId}</h2><p>{job.status} {(job.progress*100).toFixed(1)}%</p>
    <table><thead><tr><th>File</th><th>Status</th><th>Progress</th><th>Segments</th></tr></thead><tbody>
      {results.items.map(it => <tr key={it.item_id}><td>{it.filename}</td><td>{it.status}</td><td>{(it.progress*100).toFixed(0)}%</td><td>{it.segments.map(s=>`[${s.start.toFixed(1)},${s.end.toFixed(1)}] (${s.score.toFixed(2)})`).join(', ') || 'none'}</td></tr>)}
    </tbody></table></div>
}

function App(){ return <BrowserRouter><Routes><Route path='/' element={<Home/>}/><Route path='/jobs/:jobId' element={<JobDetail/>}/></Routes></BrowserRouter> }
createRoot(document.getElementById('root')).render(<App />)
