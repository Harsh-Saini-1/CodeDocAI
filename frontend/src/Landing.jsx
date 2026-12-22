import { Logo, Badge } from './ui';
import { coverage } from './data';
import {
  ArrowRight,
  GitBranch,
  Workflow,
  Check,
  FileCode2,
  BookOpen,
  ScanLine,
  FileDiff,
  GitPullRequest,
  ShieldCheck,
  CodeXml,
  ArrowDown,
  FileSearch,
  ChevronRight,
} from 'lucide-react';
import sample from './sample.json';
function Mist() {
  return (
    <svg className="mist" viewBox="0 0 1500 620" preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id="silver">
          <stop stopColor="#70869e" />
          <stop offset=".45" stopColor="#fff" />
          <stop offset=".64" stopColor="#ccd2d9" />
          <stop offset="1" stopColor="#526c88" />
        </linearGradient>
      </defs>
      {Array.from({ length: 104 }, (_, i) => (
        <path
          key={i}
          d={
            'M -60 ' +
            (130 + i * 3.4) +
            ' C 290 ' +
            (45 + i * 5.4) +
            ' 335 ' +
            (780 - i * 3.4) +
            ' 787 ' +
            (449 - i * 0.65) +
            ' S 1220 ' +
            (60 + i * 4.8) +
            ' 1560 ' +
            (170 + i * 1.5)
          }
          stroke="url(#silver)"
          opacity={0.13 + 0.11 * Math.cos(i / 12)}
          strokeWidth=".85"
          fill="none"
        />
      ))}
    </svg>
  );
}
function Preview() {
  const s = sample.summary;
  return (
    <div className="frame">
      <div className="preview">
        <div className="previewNav">
          <Logo />
          <span>
            <GitBranch /> Repository analysis
          </span>
          <span>
            <FileSearch /> Issues
          </span>
          <span>
            <BookOpen /> Documentation
          </span>
        </div>
        <div className="previewBody">
          <div className="spread">
            <b className="row">
              <GitBranch />
              {sample.repo}
            </b>
            <Badge tone="good">
              <Check /> Scanned
            </Badge>
          </div>
          <div className="previewStats">
            {[
              ['Python files', s.total_files],
              ['Functions', s.total_functions],
              ['Coverage', coverage(s)],
              ['Missing docs', s.undocumented_functions],
            ].map(([t, n]) => (
              <div key={t}>
                {t}
                <strong>{n}</strong>
              </div>
            ))}
          </div>
          <div className="previewFiles">
            <b>Repository files</b>
            {sample.files.slice(0, 3).map((f) => (
              <span className="row" key={f}>
                <FileCode2 />
                {f}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
export default function Landing({ go, cloud }) {
  return (
    <div className="public">
      <nav>
        <Logo />
        <div className="row">
          <a href="#product">Product</a>
          <a href="#workflow">How it works</a>
        </div>
        <div className="row">
          {cloud && (
            <button className="plain" onClick={() => go(false)}>
              Sign in
            </button>
          )}
          <button className="primary" onClick={() => go(true)}>
            Get started <ArrowRight />
          </button>
        </div>
      </nav>
      <main>
        <section className="hero">
          <Mist />
          <div className="eyebrow">
            <CodeXml /> Python · JavaScript · TypeScript · Java
          </div>
          <h1>
            Keep your docs
            <br />
            <span>in sync with code.</span>
          </h1>
          <p>
            Scan a GitHub repository for missing and outdated docs. Review verified suggestions and
            export the changes you trust.
          </p>
          <div className="row justify-center">
            <button className="primary" onClick={() => go(true)}>
              {cloud ? 'Get started' : 'Open dashboard'}
              <ArrowRight />
            </button>
            <a className="btn" href="#workflow">
              How it works <ArrowDown />
            </a>
          </div>
          <div id="product">
            <Preview />
            <small>Public sample scan · {sample.date}</small>
          </div>
        </section>
        <section id="workflow">
          <div className="eyebrow">
            <Workflow /> Review pipeline
          </div>
          <h2>From repository to reviewable patch</h2>
          <p>
            CodeDocAI parses source syntax without running your code. You decide whether to send
            selected public functions to Gemini.
          </p>
          <div className="steps">
            {[
              [
                ScanLine,
                'Generate',
                'Draft Google-style docstrings, JSDoc, TSDoc or Javadoc for individual functions.',
              ],
              [
                ShieldCheck,
                'Validate',
                'Compare documented arguments and exceptions with the source.',
              ],
              [GitPullRequest, 'Verify', 'Review Gemini’s independent assessment and its reasons.'],
              [
                FileDiff,
                'Revise',
                'Allow up to two corrections. Inspect the diff before exporting.',
              ],
            ].map(([Icon, t, d], i) => (
              <article key={t}>
                <div className="spread">
                  <Icon />0{i + 1}
                </div>
                <h3>{t}</h3>
                <p>{d}</p>
              </article>
            ))}
          </div>
          <footer className="spread">
            <Logo />
            <button onClick={() => go(true)}>
              Get started <ChevronRight />
            </button>
          </footer>
        </section>
      </main>
    </div>
  );
}
