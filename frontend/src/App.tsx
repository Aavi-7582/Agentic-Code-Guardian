import { useMemo, useState } from 'react'

type Severity = 'High' | 'Medium' | 'Low' | string

type ReportItem = {
  file: string
  line: number
  type: string
  severity: Severity
  description: string
  fix?: string | null
}

type ScanResponse = {
  timestamp: string
  total_findings: number
  high_count: number
  medium_count: number
  low_count: number
  summary: string
  report: ReportItem[]
}

function classNames(...parts: Array<string | false | null | undefined>) {
  return parts.filter(Boolean).join(' ')
}

function severityPill(severity: Severity) {
  const base = 'inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-semibold'
  switch (severity) {
    case 'High':
      return classNames(base, 'border-red-500/30 bg-red-500/10 text-red-200')
    case 'Medium':
      return classNames(base, 'border-amber-500/30 bg-amber-500/10 text-amber-200')
    case 'Low':
      return classNames(base, 'border-sky-500/30 bg-sky-500/10 text-sky-200')
    default:
      return classNames(base, 'border-zinc-500/30 bg-zinc-500/10 text-zinc-200')
  }
}

const API_BASE_URL = (import.meta as any).env?.VITE_API_BASE_URL || 'http://localhost:8000'

export default function App() {
  const [mode, setMode] = useState<'github' | 'upload'>('github')

  const [repoUrl, setRepoUrl] = useState('')
  const [files, setFiles] = useState<FileList | null>(null)

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [data, setData] = useState<ScanResponse | null>(null)

  const title = useMemo(() => {
    return mode === 'github' ? 'Scan a GitHub repository' : 'Scan local files'
  }, [mode])

  async function scanGitHub() {
    setLoading(true)
    setError(null)
    setData(null)
    try {
      const res = await fetch(`${API_BASE_URL}/scan-link`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_url: repoUrl.trim() }),
      })
      if (!res.ok) {
        const maybe = await res.json().catch(() => null)
        throw new Error(maybe?.detail || `Scan failed (${res.status})`)
      }
      const json = (await res.json()) as ScanResponse
      setData(json)
    } catch (e: any) {
      setError(e?.message || 'Scan failed')
    } finally {
      setLoading(false)
    }
  }

  async function scanUpload() {
    setLoading(true)
    setError(null)
    setData(null)
    try {
      if (!files || files.length === 0) throw new Error('Select at least one file')
      const form = new FormData()
      Array.from(files).forEach((f) => form.append('files', f))

      const res = await fetch(`${API_BASE_URL}/scan-upload`, {
        method: 'POST',
        body: form,
      })
      if (!res.ok) {
        const maybe = await res.json().catch(() => null)
        throw new Error(maybe?.detail || `Scan failed (${res.status})`)
      }
      const json = (await res.json()) as ScanResponse
      setData(json)
    } catch (e: any) {
      setError(e?.message || 'Scan failed')
    } finally {
      setLoading(false)
    }
  }

  const canScan = mode === 'github' ? repoUrl.trim().length > 0 : (files?.length || 0) > 0

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100">
      <div className="mx-auto max-w-6xl px-4 py-10">
        <header className="mb-10">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h1 className="text-3xl font-extrabold tracking-tight text-emerald-300">
                CodeGuardian AI
              </h1>
              <p className="mt-2 max-w-2xl text-sm text-zinc-400">
                LLM-powered sensitive data scanner with an explicit 4-agent pipeline: repository reader → PII
                detector → risk analyzer → fix generator.
              </p>
            </div>
            <a
              className="text-sm text-zinc-400 hover:text-zinc-200"
              href={`${API_BASE_URL}/docs`}
              target="_blank"
              rel="noreferrer"
              title="Open FastAPI docs"
            >
              API docs
            </a>
          </div>
        </header>

        <div className="grid gap-6 lg:grid-cols-5">
          <section className="rounded-2xl border border-zinc-800 bg-zinc-900/40 p-6 lg:col-span-2">
            <div className="mb-5 flex items-center justify-between gap-3">
              <h2 className="text-base font-semibold text-zinc-100">{title}</h2>
              <div className="inline-flex overflow-hidden rounded-xl border border-zinc-800 bg-zinc-950/40">
                <button
                  className={classNames(
                    'px-3 py-2 text-sm',
                    mode === 'github' ? 'bg-emerald-500/15 text-emerald-200' : 'text-zinc-300',
                  )}
                  onClick={() => setMode('github')}
                  type="button"
                >
                  GitHub URL
                </button>
                <button
                  className={classNames(
                    'px-3 py-2 text-sm',
                    mode === 'upload' ? 'bg-emerald-500/15 text-emerald-200' : 'text-zinc-300',
                  )}
                  onClick={() => setMode('upload')}
                  type="button"
                >
                  Upload files
                </button>
              </div>
            </div>

            {mode === 'github' ? (
              <div className="space-y-4">
                <label className="block">
                  <span className="text-sm text-zinc-300">Repository URL</span>
                  <input
                    className="mt-2 w-full rounded-xl border border-zinc-800 bg-zinc-950/50 px-3 py-2 text-sm outline-none ring-emerald-500/30 placeholder:text-zinc-600 focus:ring-2"
                    placeholder="https://github.com/user/repo"
                    value={repoUrl}
                    onChange={(e) => setRepoUrl(e.target.value)}
                    autoCapitalize="none"
                    autoCorrect="off"
                    spellCheck={false}
                  />
                </label>
                <button
                  className={classNames(
                    'w-full rounded-xl px-4 py-2.5 text-sm font-semibold transition',
                    canScan && !loading
                      ? 'bg-emerald-400 text-zinc-950 hover:bg-emerald-300'
                      : 'cursor-not-allowed bg-zinc-800 text-zinc-400',
                  )}
                  onClick={scanGitHub}
                  disabled={!canScan || loading}
                  type="button"
                >
                  {loading ? 'Agents analyzing…' : 'Scan repository'}
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                <label className="block">
                  <span className="text-sm text-zinc-300">Select files</span>
                  <input
                    className="mt-2 block w-full cursor-pointer rounded-xl border border-zinc-800 bg-zinc-950/50 text-sm text-zinc-300 file:mr-3 file:rounded-lg file:border-0 file:bg-emerald-500/15 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-emerald-200 hover:file:bg-emerald-500/20"
                    type="file"
                    multiple
                    onChange={(e) => setFiles(e.target.files)}
                  />
                </label>
                <button
                  className={classNames(
                    'w-full rounded-xl px-4 py-2.5 text-sm font-semibold transition',
                    canScan && !loading
                      ? 'bg-emerald-400 text-zinc-950 hover:bg-emerald-300'
                      : 'cursor-not-allowed bg-zinc-800 text-zinc-400',
                  )}
                  onClick={scanUpload}
                  disabled={!canScan || loading}
                  type="button"
                >
                  {loading ? 'Agents analyzing…' : 'Scan uploaded files'}
                </button>
              </div>
            )}

            <div className="mt-6 rounded-xl border border-zinc-800 bg-zinc-950/40 p-4 text-xs text-zinc-400">
              <div className="font-semibold text-zinc-200">Tip</div>
              <div className="mt-1">
                For public GitHub repos, scanning downloads the repo ZIP on the backend and skips heavy dirs like{' '}
                <code className="rounded bg-zinc-900 px-1 py-0.5">node_modules</code>.
              </div>
            </div>
          </section>

          <section className="rounded-2xl border border-zinc-800 bg-zinc-900/40 p-6 lg:col-span-3">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-base font-semibold text-zinc-100">Sensitive Data Risk Report</h2>
              {data ? (
                <div className="text-xs text-zinc-400">
                  {data.total_findings} findings • {data.high_count} high • {data.medium_count} medium •{' '}
                  {data.low_count} low
                </div>
              ) : null}
            </div>

            {error ? (
              <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-200">
                {error}
              </div>
            ) : null}

            {!data && !error ? (
              <div className="rounded-xl border border-zinc-800 bg-zinc-950/40 p-6 text-sm text-zinc-400">
                Run a scan to generate a report.
              </div>
            ) : null}

            {data ? (
              <div className="space-y-4">
                <div className="rounded-xl border border-zinc-800 bg-zinc-950/40 p-4 text-sm text-zinc-300">
                  <div className="font-semibold text-zinc-100">Summary</div>
                  <div className="mt-1 text-zinc-400">{data.summary}</div>
                </div>

                {data.report.length === 0 ? (
                  <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-6 text-sm text-emerald-200">
                    Clean scan. No sensitive data exposure detected.
                  </div>
                ) : (
                  data.report.map((item, idx) => (
                    <div key={idx} className="rounded-2xl border border-zinc-800 bg-zinc-950/40 p-5">
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                        <div className="min-w-0">
                          <div className="truncate font-mono text-xs text-emerald-200">
                            {item.file} • line {item.line}
                          </div>
                          <div className="mt-1 text-sm font-semibold text-zinc-100">{item.type}</div>
                        </div>
                        <div className={severityPill(item.severity)}>{item.severity} risk</div>
                      </div>

                      <p className="mt-3 text-sm text-zinc-400">{item.description}</p>

                      {item.fix ? (
                        <div className="mt-4 overflow-hidden rounded-xl border border-zinc-800 bg-zinc-950">
                          <div className="flex items-center justify-between gap-3 border-b border-zinc-800 px-4 py-2">
                            <div className="text-xs font-semibold text-zinc-200">Suggested fix</div>
                            <button
                              className="text-xs text-zinc-400 hover:text-zinc-200"
                              type="button"
                              onClick={() => navigator.clipboard.writeText(item.fix || '')}
                            >
                              Copy
                            </button>
                          </div>
                          <pre className="max-h-80 overflow-auto p-4 text-xs leading-relaxed text-emerald-200">
                            <code className="whitespace-pre-wrap">{item.fix}</code>
                          </pre>
                        </div>
                      ) : null}
                    </div>
                  ))
                )}
              </div>
            ) : null}
          </section>
        </div>

        <footer className="mt-10 text-xs text-zinc-500">
          Backend: FastAPI • LLM: Groq • Agents: 1) reader 2) detector 3) analyzer 4) fixer
        </footer>
      </div>
    </div>
  )
}

