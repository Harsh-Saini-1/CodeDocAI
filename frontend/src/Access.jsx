import { useEffect, useState } from 'react';
import Landing from './Landing';
import { Logo } from './ui';
import { ArrowLeft, MailCheck } from 'lucide-react';
import { cloneElement } from 'react';
import { auth, getAutoConfirm } from './services/auth';
import { apiFetch } from './services/api';

export default function Access({ children }) {
  const [session, setSession] = useState(null);
  const [opened, setOpened] = useState(false);
  const [demo, setDemo] = useState(false);
  const [message, setMessage] = useState('');
  const [signup, setSignup] = useState(false);
  const [pending, setPending] = useState('');
  const [wait, setWait] = useState(0);
  const [autoConfirm, setAutoConfirm] = useState(null);
  const sendingEmail = autoConfirm !== true && Boolean(signup || pending);
  useEffect(() => {
    if (!opened || !auth) return;
    let active = true;
    getAutoConfirm().then(value => {
      if (active) setAutoConfirm(value);
    });
    return () => { active = false; };
  }, [opened, signup]);
  useEffect(() => {
    if (!wait) return;
    const timer = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (auth) {
      const { data } = auth.onAuthStateChange((_, next) => setSession(next));
      return () => data.subscription.unsubscribe();
    }
    apiFetch('/')
      .then((info) => {
        if (!info.local) setMessage('This deployment needs Supabase browser settings.');
        else if (sessionStorage.getItem('demo')) setDemo(true);
      })
      .catch((e) => setMessage(e.message));
  }, []);

  async function enter(event) {
    event.preventDefault();
    if (busy || (sendingEmail && wait)) return;
    setBusy(true);
    setMessage('');
    try {
      if (!auth) {
        if (!(await apiFetch('/')).local) throw Error('Configure Supabase before signing in.');
        sessionStorage.setItem('demo', '1');
        setDemo(true);
        return;
      }
      const fields = new FormData(event.currentTarget);
      const email = pending || fields.get('email').trim();
      const options = { emailRedirectTo: window.location.origin + '/' };
      if (pending) {
        if (await getAutoConfirm() === true) {
          setPending('');
          setSignup(false);
          setAutoConfirm(true);
          setMessage('New accounts no longer need email confirmation. Try signing in with your existing password.');
          return;
        }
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
      const { data, error } = signup
        ? await auth.signUp({ email, password, options })
        : await auth.signInWithPassword({ email, password });
      if (error?.code === 'email_not_confirmed') {
        if (await getAutoConfirm() === true) {
          setAutoConfirm(true);
          setMessage('This earlier signup still needs confirmation. To test immediately, create a new account with another email you own.');
        } else {
          setPending(email);
        }
        return;
      }
      if (signup && (error?.code === 'user_already_exists' || /already registered/i.test(error?.message || ''))) {
        setSignup(false);
        setMessage('That account already exists. Sign in with your original password.');
        return;
      }
      if (error) throw error;
      if (data.session) {
        setSession(data.session);
      } else if (autoConfirm === true) {
        setSignup(false);
        setMessage('No session was returned. Try signing in with your email and password.');
      } else {
        setPending(email);
        setWait(60);
      }
    } catch (e) {
      if (e.code === 'over_email_send_rate_limit' || /email rate limit/i.test(e.message)) {
        setWait(60);
        setMessage(
          'Supabase reached its email limit. Check your inbox and spam for an earlier link. If none arrived, wait about an hour before trying again. For built-in email, use your Supabase team address.',
        );
      } else {
        setMessage(e.message);
      }
    } finally {
      setBusy(false);
    }
  }

  if (demo || session)
    return cloneElement(children, { key: session?.user.id || 'local', user: session?.user });
  if (!opened)
    return (
      <Landing
        cloud={!!auth}
        go={(create) => {
          setSignup(!!auth && create);
          setOpened(true);
          window.scrollTo(0, 0);
        }}
      />
    );
  return (
    <main className="auth">
      <form className="card stack" onSubmit={enter}>
        <button
          type="button"
          className="plain self-start"
          onClick={() => {
            setOpened(false);
            setPending('');
            setMessage('');
          }}
        >
          <ArrowLeft /> Home
        </button>
        <Logo />
        <div>
          <h1>
            {pending
              ? 'Check your email'
              : signup
                ? 'Create your account'
                : auth
                  ? 'Welcome back'
                  : 'Local workspace'}
          </h1>
          <p>
            {pending
              ? 'Open the confirmation link for ' +
                pending +
                ' and sign in. Check your spam folder too.'
              : signup
                ? autoConfirm === true
                  ? 'Use an email you own. New accounts open the dashboard without a confirmation email.'
                  : 'Use an email you can access. If confirmation is required, we’ll show the next step.'
                : auth
                  ? 'Sign in to review your repositories.'
                  : 'History is shared on this computer.'}
          </p>
        </div>
        {auth && !pending && (
          <>
            <label>
              Email
              <input
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@company.com"
                required
              />
            </label>
            <label>
              Password
              <input
                name="password"
                type="password"
                autoComplete={signup ? 'new-password' : 'current-password'}
                required
              />
            </label>
          </>
        )}
        {message && (
          <p role="alert" className="notice">
            {message}
          </p>
        )}
        <button className="primary" disabled={busy || (sendingEmail && wait > 0)}>
          {pending && <MailCheck />}
          {busy
            ? 'Connecting…'
            : sendingEmail && wait
              ? 'Email paused (' + wait + 's)'
              : pending
                ? 'Resend confirmation email'
                : signup
                  ? 'Create account'
                  : auth
                    ? 'Sign in'
                    : 'Open dashboard'}
        </button>
        {auth && (
          <button
            type="button"
            disabled={busy}
            className="plain"
            onClick={() => {
              setSignup(!pending && !signup);
              setPending('');
              setMessage('');
            }}
          >
            {pending || signup ? 'Back to sign in' : 'Create an account'}
          </button>
        )}
      </form>
    </main>
  );
}
