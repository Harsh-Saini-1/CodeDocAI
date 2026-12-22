import { useEffect, useState } from 'react';
import { apiFetch, pollJob } from '../services/api';
import DocumentationCard from './documentation/DocumentationCard';

export function Coverage({result}) {
  const {total_functions:total,documented_functions:count,stale_functions:stale} = result.summary;
  const percent = total ? Math.round(count*100/total) : 0;
  return <section className="rounded-xl border border-slate-700 bg-slate-900 p-5 space-y-4 text-sm">
    <h3 className="font-semibold break-all">{result.repository}</h3>
    <div className="flex justify-between text-slate-300"><span>Docstring coverage</span><span>{count} of {total} {total ? ' / '+percent+'%' : ''}</span></div>
    <div className="bg-slate-800 rounded-full h-2"><div className="bg-emerald-400 rounded-full h-2" style={{width:percent+'%'}}/></div>
    <p className="text-slate-400">{total-count} missing · {stale} potentially stale · {result.errors.length} parse errors</p>
    <div className="max-h-60 overflow-auto divide-y divide-slate-800">
      {result.functions.filter(fn=>fn.issue).slice(0,100).map((fn,i)=><div key={i} className="py-3">
        <span className={fn.issue==='stale'?'text-orange-300':'text-amber-200'}>{fn.issue==='stale'?'High · Stale':'Medium · Missing'}</span>
        <code className="ml-3 break-all">{fn.name}()</code>
        <span className="ml-3 text-slate-400 break-all">{fn.file} · line {fn.line}</span>
        {fn.warnings?.map(w=><p key={w} className="mt-1 text-slate-400">{w}</p>)}
      </div>)}
    </div>
    {total-count+stale>100 && <p>Showing the first 100 issues.</p>}
  </section>;
}

export default function Scans() {
  const [jobs,setJobs]=useState([]);
  const [result,setResult]=useState(null);
  const [message,setMessage]=useState('');
  const [busy,setBusy]=useState(false);
  const refresh=()=>apiFetch('/api/jobs').then(setJobs).catch(e=>setMessage(e.message));
  useEffect(()=>{refresh();},[]);
  async function open(id) {
    setBusy(true);
    setResult(null);
    setMessage('Loading scan...');
    try {
      setResult(await pollJob(id,setMessage));
      setMessage('');
      refresh();
    } catch(e) {setMessage(e.message);}
    finally {setBusy(false);}
  }
  return <section className="space-y-3">
    <h3 className="text-sm font-semibold flex justify-between">Recent scans<button className="text-blue-300" onClick={refresh}>Refresh</button></h3>
    <div className="bg-slate-900 rounded-xl divide-y divide-slate-800 border border-slate-700 max-h-64 overflow-auto">
      {!jobs.length && <p className="text-sm text-slate-400 p-5">Run a repository scan to see coverage and documentation issues here.</p>}
      {jobs.map(job=><button key={job.id} disabled={busy} onClick={()=>open(job.id)} className="flex items-center gap-3 p-4 w-full text-sm hover:bg-slate-800 text-left">
        <span className="text-slate-400 capitalize">{job.kind}</span>
        <span className="flex-1 truncate">{job.repo.replace('https://github.com/','')}</span>
        <span className="hidden sm:block text-slate-400">{new Date(job.created*1000).toLocaleString()}</span>
        <span className={job.state==='complete'?'text-emerald-300':'text-amber-300'}>{job.state}</span>
      </button>)}
    </div>
    {message && <p role="status" className="text-sm text-amber-300">{message}</p>}
    {result?.summary && <Coverage result={result}/>}
    {result?.suggestions && <h4>{result.repository} · {result.generated_count} suggestions</h4>}
    {result?.suggestions?.map(s=><DocumentationCard key={s.database_id} suggestion={s}/>)}
    {result?.errors.map((e,i)=><p className="text-amber-300" key={i}>{e.file} · {e.error}</p>)}
  </section>;
}
