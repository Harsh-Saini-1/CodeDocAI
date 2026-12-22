import { useEffect, useState } from 'react';
import { FileCode2, GitBranch, ScanLine, FileDiff } from 'lucide-react';
import { auth } from './services/auth';
import { apiFetch } from './services/api';

export default function Access({ children }) {
  const [session, setSession] = useState(null);
  const [demo, setDemo] = useState(false);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (auth) {
      const {data} = auth.onAuthStateChange((_, next) => setSession(next));
      return () => data.subscription.unsubscribe();
    }
    apiFetch('/').then(info => {
      if (!info.local) setMessage('This deployment needs Supabase browser settings.');
      else if (sessionStorage.getItem('demo')) setDemo(true);
    }).catch(e => setMessage(e.message));
  }, []);

  async function enter(event) {
    event.preventDefault();
    setBusy(true);
    setMessage('');
    try {
      if (!auth) {
        if (!(await apiFetch('/')).local) throw Error('Configure Supabase before signing in.');
        sessionStorage.setItem('demo','1');
        setDemo(true);
        return;
      }
      const details = Object.fromEntries(new FormData(event.currentTarget));
      const signup = event.nativeEvent.submitter?.value === 'signup';
      const {data,error} = signup ? await auth.signUp({ ...details, options: { emailRedirectTo: window.location.origin + '/' } }) : await auth.signInWithPassword(details);
      if (error) throw error;
      if (!data.session) setMessage('Check your email to confirm your account.');
    } catch (e) { setMessage(e.message); }
    finally { setBusy(false); }
  }

  if (demo || session) return <div key={session?.user.id || 'local'}>{children}</div>;
  return <main className="min-h-screen bg-slate-950 bg-[radial-gradient(ellipse_at_top_left,#162e53,transparent_66%)] grid place-content-center px-6 py-14">
    <div className="max-w-5xl grid md:grid-cols-[1.6fr_1fr] gap-12 items-center">
      <section>
        <div className="flex gap-2 items-center font-semibold text-lg"><FileCode2 className="text-blue-400"/> CodeDocAI</div>
        <h1 className="text-4xl lg:text-6xl font-semibold tracking-tight mt-12 leading-tight">Find Python docs<br/>that fell <span className="text-blue-400">out of sync.</span></h1>
        <p className="text-slate-300 mt-5 leading-7 max-w-md">Check coverage on a public GitHub repository. Review Gemini suggestions against the source before exporting a patch.</p>
        <div className="mt-10 flex flex-wrap gap-5 text-sm text-slate-400">
          {[[GitBranch,'Public repos'],[ScanLine,'Static checks'],[FileDiff,'Patch review']].map(([Icon,label])=><span key={label} className="flex items-center gap-2"><Icon size={16}/>{label}</span>)}
        </div>
      </section>
      <form className="rounded-2xl border border-slate-700 bg-slate-900 p-7 space-y-4 shadow-2xl" onSubmit={enter}>
        <h2 className="text-xl font-semibold">{auth ? 'Your workspace' : 'Local workspace'}</h2>
        {auth ? ['email','password'].map(name=><label className="block capitalize text-sm text-slate-300" key={name}>{name}
          <input className="block w-full mt-2 bg-slate-950 rounded-lg border border-slate-700 p-3" type={name} name={name} required/>
        </label>) : <p className="text-sm leading-6 text-slate-400">Explore the dashboard and scan public code without an account. History stays in this computer's local database.</p>}
        <button disabled={busy} className="w-full bg-blue-600 hover:bg-blue-500 rounded-lg p-3 font-medium text-white">{busy ? 'Connecting…' : auth ? 'Sign in' : 'Open dashboard'}</button>
        {auth && <button value="signup" disabled={busy} className="w-full text-blue-300 text-sm">Create an account</button>}
        {message && <p role="alert" className="text-sm text-amber-300">{message}</p>}
      </form>
    </div>
  </main>;
}
