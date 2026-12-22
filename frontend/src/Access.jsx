import { useEffect, useState } from 'react';
import { FileCode2, GitBranch, ScanLine, FileDiff } from 'lucide-react';
import { auth } from './services/auth';
import { apiFetch } from './services/api';

export default function Access({ children }) {
  const [session, setSession] = useState(null);
  const [demo, setDemo] = useState(false);
  const [message, setMessage] = useState('');
  const [signup, setSignup] = useState(false);
  const [pending, setPending] = useState('');
  const [wait, setWait] = useState(0);
  const sendingEmail = Boolean(signup || pending);
  useEffect(() => {
    if (!wait) return;
    const timer = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);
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
    if (busy || (sendingEmail && wait)) return;
    setBusy(true);
    setMessage('');
    try {
      if (!auth) {
        if (!(await apiFetch('/')).local) throw Error('Configure Supabase before signing in.');
        sessionStorage.setItem('demo','1');
        setDemo(true);
        return;
      }
      const fields = new FormData(event.currentTarget);
      const email = pending || fields.get('email').trim();
      const options = { emailRedirectTo: window.location.origin + '/' };
      if (pending) {
        const { error } = await auth.resend({ type: 'signup', email, options });
        if (error) throw error;
        setWait(60);
        setMessage('Confirmation requested. Check your inbox and spam folder.');
        return;
      }
      const password = fields.get('password');
      if (!email || !password) {
        setMessage('Enter both your email address and password.');
        return;
      }
      const {data,error} = signup
        ? await auth.signUp({ email, password, options })
        : await auth.signInWithPassword({ email, password });
      if (error?.code === 'email_not_confirmed') {
        setPending(email);
        return;
      }
      if (error) throw error;
      if (!data.session) { setPending(email); setWait(60); }
    } catch (e) {
      if (e.code === 'over_email_send_rate_limit' || /email rate limit/i.test(e.message)) {
        setWait(60);
        setMessage('Supabase reached its email limit. Check your inbox and spam for an earlier link. If none arrived, wait about an hour before trying again. For built-in email, use your Supabase team address.');
      } else {
        setMessage(e.message);
      }
    }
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
        <h2 className="text-xl font-semibold">{pending ? 'Check your email' : signup ? 'Create your account' : auth ? 'Sign in' : 'Local workspace'}</h2>
        {pending ? <p className="text-sm text-slate-300 break-words">Check {pending} for a confirmation link. Once confirmed, sign in. Check your spam folder too.</p>
          : auth ? <>
            {signup && <p className="text-sm text-slate-300">Use an email you can access. We’ll send a confirmation link.</p>}
            <label className="block text-sm text-slate-300">Email
              <input type="email" name="email" autoComplete="email" required className="block w-full mt-2 bg-slate-950 rounded-lg border border-slate-700 p-3"/>
            </label>
            <label className="block text-sm text-slate-300">Password
              <input type="password" name="password" autoComplete={signup ? 'new-password' : 'current-password'} required className="block w-full mt-2 bg-slate-950 rounded-lg border border-slate-700 p-3"/>
            </label>
          </> : <p className="text-sm text-slate-400">Scan public code locally without an account.</p>}
        <button type="submit" disabled={busy || (sendingEmail && wait > 0)} className="w-full disabled:opacity-50 bg-blue-600 hover:bg-blue-500 rounded-lg p-3 font-medium text-white">{busy ? 'Connecting…' : sendingEmail && wait > 0 ? 'Email paused (' + wait + 's)' : pending ? 'Resend confirmation email' : signup ? 'Create account' : auth ? 'Sign in' : 'Open dashboard'}</button>
        {auth && <button type="button" disabled={busy} className="w-full text-blue-300 text-sm" onClick={() => {
          setSignup(!pending && !signup);
          setPending('');
          setMessage('');
        }}>{pending || signup ? 'Back to sign in' : 'Create an account'}</button>}
        {message && <p role="alert" className="text-sm text-amber-300">{message}</p>}
      </form>
    </div>
  </main>;
}
