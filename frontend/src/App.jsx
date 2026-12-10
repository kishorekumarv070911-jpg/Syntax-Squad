import OwnershipPanel from "./OwnershipPanel.jsx";
import PhoenixPage from "./PhoenixPage.jsx";
import CentrePage from './CentrePage.jsx'
import VaultPage from './VaultPage.jsx'
import GenerationPage from './GenerationPage.jsx'
import ForensicsPage from './ForensicsPage.jsx'
import AuditPage from './AuditPage.jsx'
import MonitoringPage from './MonitoringPage.jsx'
import { useEffect, useState } from 'react'



import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
} from 'react-router'

import {
  ShieldCheck,
  LayoutDashboard,
  FileText,
  LockKeyhole,
  QrCode,
  Radar,
  Search,
  RefreshCw,
  Fingerprint,
  Database,
  Building2,
  Users,
  Activity,
  Clock,
  Server,
  AlertTriangle,
  ChevronRight,
  Wifi,
  WifiOff,
} from 'lucide-react'

import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'

import {
  getHealth,
  getSpecification,
  login,
  logout,
} from './services/api.js'


// Navigation configuration

const navigation = [
  {
    name: 'Command Dashboard',
    path: '/',
    icon: LayoutDashboard,
  },
  {
    name: 'Paper Generation & IRT',
    path: '/generation',
    icon: FileText,
  },
  {
    name: 'Assignment & Trustee Vault',
    path: '/vault',
    icon: LockKeyhole,
  },
  {
    name: 'Centre Portal & Offline QR',
    path: '/centres',
    icon: QrCode,
  },
  {
    name: 'Insider Risk Monitoring',
    path: '/monitoring',
    icon: Radar,
  },
  {
    name: 'Forensic Investigation',
    path: '/forensics',
    icon: Search,
  },
  {
    name: 'Phoenix Recovery',
    path: '/phoenix',
    icon: RefreshCw,
  },
  {
    name: 'Access Management & Audit',
    path: '/audit',
    icon: Fingerprint,
  },
]


// Sidebar component

function Sidebar() {
  return (
    <aside className="flex flex-col border-r border-slate-800 bg-[#0b111c] lg:fixed lg:inset-y-0 lg:w-72">

      <div className="border-b border-slate-800 p-6">

        <div className="flex items-center gap-3">

          <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3">
            <ShieldCheck
              size={30}
              className="text-cyan-400"
            />
          </div>

          <div>
            <h1 className="text-xl font-black tracking-wider text-white">
              GHOST PAPER
            </h1>

            <p className="text-[10px] tracking-[0.25em] text-cyan-400">
              PHANTOM PROTOCOL
            </p>
          </div>

        </div>

      </div>

      <nav className="flex-1 overflow-y-auto p-4">

        <p className="mb-4 px-3 text-[11px] font-bold tracking-widest text-slate-500">
          COMMAND MODULES
        </p>

        {navigation.map(({ name, path, icon: Icon }) => (

          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              `mb-2 flex items-center gap-3 rounded-xl border px-4 py-3 text-sm transition ${
                isActive
                  ? 'border-cyan-500/25 bg-cyan-500/10 text-cyan-400'
                  : 'border-transparent text-slate-400 hover:bg-slate-800 hover:text-white'
              }`
            }
          >

            <Icon size={19} className="shrink-0" />

            <span className="flex-1">{name}</span>

            <ChevronRight size={14} />

          </NavLink>

        ))}

      </nav>

      <div className="border-t border-slate-800 p-5">

        <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">

          <p className="text-xs font-bold text-amber-400">
            DEVELOPMENT MODE
          </p>

          <p className="mt-2 text-xs leading-relaxed text-slate-400">
            Synthetic examination data.
            PHANTOM security modules integrated.
          </p>

        </div>

        <p className="mt-4 text-center text-xs tracking-widest text-slate-500">
          SYNTAX SQUAD
        </p>

      </div>

    </aside>
  )
}


// Reusable statistics card

function StatCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-[#101827] p-5 transition hover:border-cyan-500/30">

      <div className="flex items-center justify-between">

        <p className="text-sm text-slate-400">
          {title}
        </p>

        <div className="rounded-lg bg-cyan-500/10 p-2">

          <Icon size={21} className="text-cyan-400" />

        </div>

      </div>

      <h2 className="mt-4 text-3xl font-bold text-white">
        {value ?? '—'}
      </h2>

      <p className="mt-2 text-xs text-slate-500">
        {subtitle}
      </p>

    </div>
  )
}


// Reusable dashboard panel

function SectionCard({ title, children }) {
  return (
    <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

      <h2 className="mb-5 text-lg font-semibold text-white">
        {title}
      </h2>

      {children}

    </section>
  )
}


// Connection status indicator

function StatusBadge({ online, checked }) {

  const label = online
    ? 'Connected'
    : checked
      ? 'Unavailable'
      : 'Checking'

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full px-3 py-2 text-xs font-semibold ${
        online
          ? 'bg-emerald-500/10 text-emerald-400'
          : 'bg-amber-500/10 text-amber-400'
      }`}
    >

      <span className="h-2 w-2 rounded-full bg-current" />

      {label}

    </span>
  )
}


// Main command dashboard

function CommandDashboard() {

  const [health, setHealth] = useState(null)
  const [spec, setSpec] = useState(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [lastChecked, setLastChecked] = useState(null)

  useEffect(() => {

    let active = true

    async function loadData() {

      const [healthResult, specResult] =
        await Promise.allSettled([
          getHealth(),
          getSpecification(),
        ])

      if (!active) return

      setHealth(
        healthResult.status === 'fulfilled'
          ? healthResult.value
          : null
      )

      setSpec(
        specResult.status === 'fulfilled'
          ? specResult.value
          : null
      )

      setLastChecked(new Date())

    }

    loadData()

    const timer = setInterval(loadData, 10000)

    return () => {
      active = false
      clearInterval(timer)
    }

  }, [refreshKey])


  const backendOnline = health?.status === 'online'

  const centreData = spec
    ? [
        {
          name: 'Online',
          value: spec.online_centres,
        },
        {
          name: 'Offline',
          value: spec.offline_centres,
        },
      ]
    : []


  const modules = [
    'Paper Engine & IRT Fairness',
    'Cryptography & Secure Release',
    'Monitoring & Forensic Intelligence',
    'Phoenix Recovery',
    'Access Management & Audit',
  ]


  const timeline = [
    {
      time: 'T − 6 HOURS',
      title: 'Generation & Encryption',
      description: 'Generate, validate and encrypt examination papers.',
    },
    {
      time: 'T − 30 MINUTES',
      title: 'Blind Assignment',
      description: 'Prepare verifiable centre assignments.',
    },
    {
      time: 'EXAMINATION TIME',
      title: 'Authorized Release',
      description: 'Trustee, time and centre identity verification.',
    },
  ]


  return (
    <div className="space-y-6">

      {/* Dashboard heading */}

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <p className="text-xs font-bold tracking-[0.3em] text-cyan-400">
            PHANTOM CONTROL SYSTEM
          </p>

          <h1 className="mt-2 text-3xl font-bold text-white">
            Command Dashboard
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Central examination security management
          </p>

        </div>

        <button
          onClick={() => setRefreshKey((key) => key + 1)}
          className="flex items-center gap-2 rounded-xl border border-slate-700 bg-[#101827] px-4 py-3 text-sm text-slate-300 hover:border-cyan-500"
        >

          <RefreshCw size={16} />

          Refresh Data

        </button>

      </div>


      {/* Prototype warning */}

      <div className="flex items-center gap-3 rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">

        <AlertTriangle
          size={20}
          className="shrink-0 text-amber-400"
        />

        <p className="text-sm text-amber-300">
          Integrated security prototype. Live generation results are available in Paper Generation & IRT.
        </p>

      </div>


      {/* Examination statistics */}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        <StatCard
          title="Examination Centres"
          value={spec?.total_centres}
          subtitle="Required centre count"
          icon={Building2}
        />

        <StatCard
          title="Question Bank"
          value={spec?.total_questions?.toLocaleString()}
          subtitle="Synthetic question bank specification"
          icon={Database}
        />

        <StatCard
          title="Paper Variants"
          value={spec?.total_papers}
          subtitle="Required unique papers"
          icon={FileText}
        />

        <StatCard
          title="Trustee Threshold"
          value={
            spec
              ? `${spec.required_approvals}/${spec.total_trustees}`
              : null
          }
          subtitle="Required approvals"
          icon={Users}
        />

      </div>


      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        {/* Centre distribution chart */}

        <SectionCard title="Centre Distribution">

          <p className="text-xs text-slate-500">
            Configured centre distribution
          </p>

          {spec ? (

            <>
              <div className="h-64 w-full">

                <ResponsiveContainer width="100%" height="100%">

                  <PieChart>

                    <Pie
                      data={centreData}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={65}
                      outerRadius={95}
                      paddingAngle={4}
                    >

                      <Cell fill="#06b6d4" />

                      <Cell fill="#f59e0b" />

                    </Pie>

                    <Tooltip
                      contentStyle={{
                        background: '#101827',
                        border: '1px solid #334155',
                        borderRadius: '10px',
                      }}
                      itemStyle={{ color: '#ffffff' }}
                    />

                  </PieChart>

                </ResponsiveContainer>

              </div>

              <div className="grid grid-cols-2 gap-4">

                <div className="rounded-xl bg-[#080c14] p-4">

                  <Wifi className="mb-2 text-cyan-400" />

                  <p className="text-sm text-slate-400">
                    Online Centres
                  </p>

                  <p className="mt-1 text-2xl font-bold text-white">
                    {spec.online_centres}
                  </p>

                </div>

                <div className="rounded-xl bg-[#080c14] p-4">

                  <WifiOff className="mb-2 text-amber-400" />

                  <p className="text-sm text-slate-400">
                    Offline Centres
                  </p>

                  <p className="mt-1 text-2xl font-bold text-white">
                    {spec.offline_centres}
                  </p>

                </div>

              </div>
            </>

          ) : (

            <p className="py-20 text-center text-slate-500">
              {lastChecked
                ? 'Specification API unavailable.'
                : 'Loading examination specification...'}
            </p>

          )}

        </SectionCard>


        {/* Live health monitoring */}

        <SectionCard title="Live System Health">

          <div className="space-y-4">

            <div className="flex items-center justify-between gap-3 rounded-xl bg-[#080c14] p-4">

              <div className="flex items-center gap-3">

                <Server className="text-cyan-400" />

                <span className="text-sm">
                  FastAPI Health Check
                </span>

              </div>

              <StatusBadge
                online={backendOnline}
                checked={Boolean(lastChecked)}
              />

            </div>


            <div className="flex items-center justify-between gap-3 rounded-xl bg-[#080c14] p-4">

              <div className="flex items-center gap-3">

                <Database className="text-cyan-400" />

                <span className="text-sm">
                  SQLite Database
                </span>

              </div>

              <StatusBadge
                online={health?.database === 'connected'}
                checked={Boolean(lastChecked)}
              />

            </div>


            <div className="flex items-center justify-between gap-3 rounded-xl bg-[#080c14] p-4">

              <div className="flex items-center gap-3">

                <Activity className="text-cyan-400" />

                <span className="text-sm">
                  Specification API
                </span>

              </div>

              <StatusBadge
                online={Boolean(spec)}
                checked={Boolean(lastChecked)}
              />

            </div>


            <div className="rounded-xl border border-slate-800 p-4">

              <p className="text-xs text-slate-500">
                Backend Version
              </p>

              <p className="mt-1 font-semibold text-white">
                {health?.version ?? 'Unavailable'}
              </p>

            </div>

            <p className="text-xs text-slate-500">
              Automatic refresh: every 10 seconds
            </p>

            <p className="text-xs text-slate-500">
              Last checked:{' '}
              {lastChecked?.toLocaleTimeString() ?? 'Pending'}
            </p>

          </div>

        </SectionCard>

      </div>


      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        {/* Examination timeline */}

        <SectionCard title="Examination Release Timeline">

          <p className="mb-5 text-xs text-amber-400">
            Protocol schedule - accelerated demo clock
          </p>

          <div className="space-y-5">

            {timeline.map((item) => (

              <div
                key={item.time}
                className="flex gap-4"
              >

                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-cyan-500/20 bg-cyan-500/10">

                  <Clock
                    size={19}
                    className="text-cyan-400"
                  />

                </div>

                <div>

                  <p className="text-xs font-bold tracking-wider text-cyan-400">
                    {item.time}
                  </p>

                  <h3 className="mt-1 font-semibold text-white">
                    {item.title}
                  </h3>

                  <p className="mt-1 text-sm text-slate-400">
                    {item.description}
                  </p>

                </div>

              </div>

            ))}

          </div>

        </SectionCard>


        {/* Independent module status */}

        <SectionCard title="Security Module Integration">

          <div className="space-y-3">

            {modules.map((module) => (

              <div
                key={module}
                className="flex items-center justify-between gap-3 rounded-xl bg-[#080c14] p-4"
              >

                <p className="text-sm text-slate-300">
                  {module}
                </p>

                <span className="rounded-full bg-cyan-500/10 px-3 py-1 text-xs text-cyan-400">
                  Demo Available
                </span>

              </div>

            ))}

          </div>

        </SectionCard>

      </div>

    </div>
  )
}


// Temporary pages awaiting module integration

function PendingPage({ title }) {

  return (
    <div>

      <p className="text-xs font-bold tracking-widest text-cyan-400">
        GHOST PAPER MODULE
      </p>

      <h1 className="mt-3 text-3xl font-bold text-white">
        {title}
      </h1>

      <div className="mt-8 rounded-2xl border border-slate-800 bg-[#101827] p-12 text-center">

        <ShieldCheck
          size={60}
          className="mx-auto mb-6 text-cyan-400"
        />

        <h2 className="text-xl font-bold text-white">
          Module Integration Pending
        </h2>

        <p className="mx-auto mt-4 max-w-md text-sm leading-relaxed text-slate-400">
          Navigation is available. Functional controls and
          verified data will be connected during module integration.
        </p>

      </div>

    </div>
  )
}



// Ghost Identity authentication

function SessionBar({ session, setSession }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function handleLogin(event) {
    event.preventDefault()
    setBusy(true)
    setError('')

    try {
      const result = await login(username, password)

      setSession({
        token: result.access_token,
        username: result.username,
        role: result.role,
        centreId: result.centre_id,
      })

      setUsername('')
    } catch {
      setError('Login failed. Check credentials and backend.')
    } finally {
      setPassword('')
      setBusy(false)
    }
  }

  async function handleLogout() {
    setBusy(true)
    setError('')

    try {
      await logout(session.token)
    } catch {
      setError('Server logout failed. Local session cleared.')
    } finally {
      setSession(null)
      setBusy(false)
    }
  }

  const inputClass =
    'rounded-lg border border-slate-700 bg-[#080c14] px-3 py-2 text-sm text-white'

  const buttonClass =
    'rounded-lg bg-cyan-600 px-4 py-2 text-sm font-bold text-white disabled:opacity-50'

  return (
    <div className="space-y-2">
      {session ? (
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm text-emerald-400">
            Authenticated: {session.username}
          </span>

          <span className="rounded-lg bg-cyan-500/10 px-3 py-2 text-xs uppercase text-cyan-400">
            {session.role}
          </span>

          <button
            onClick={handleLogout}
            disabled={busy}
            className={buttonClass}
          >
            Logout
          </button>
        </div>
      ) : (
        <form
          onSubmit={handleLogin}
          className="flex flex-wrap items-center gap-2"
        >
          <input
            className={inputClass}
            placeholder="Username"
            aria-label="Username"
            autoComplete="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />

          <input
            className={inputClass}
            type="password"
            placeholder="Password"
            aria-label="Password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />

          <button
            disabled={busy}
            className={buttonClass}
            type="submit"
          >
            {busy ? 'Authenticating...' : 'Authenticate'}
          </button>
        </form>
      )}

      {error && (
        <p role="alert" className="text-xs text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

// Common website layout

function DashboardLayout() {
  const [session, setSession] = useState(null)

  return (
    <div className="min-h-screen bg-[#080c14] text-slate-200">

      <Sidebar />

      <div className="lg:ml-72">

        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 bg-[#0b111c] px-6 py-4">

          <div className="flex items-center gap-4">

            <ShieldCheck className="text-cyan-400" />

            <span className="text-sm font-bold tracking-wider">
              GHOST COMMAND CENTRE
            </span>

          </div>

          <SessionBar
            session={session}
            setSession={setSession}
          />

        </header>


        <main className="p-4 sm:p-6 lg:p-8">

          <Routes>

            <Route
              path="/"
              element={<CommandDashboard />}
            />

            {navigation.slice(1).map((item) => (

              <Route
                key={item.path}
                path={item.path}
                element={
                  item.path === '/monitoring'
                    ? <MonitoringPage
                        key={session?.token ?? 'guest'}
                        session={session}
                      />
                    : item.path === '/audit'
                      ? <AuditPage
                          key={session?.token ?? 'guest'}
                          session={session}
                        />
                      : item.path === '/forensics'
                      ? <ForensicsPage
                          key={session?.token ?? 'guest'}
                          session={session}
                        />
                      : item.path === '/generation'
                      ? <GenerationPage />
                      : item.path === '/vault'
                      ? <><VaultPage
                          key={session?.token ?? 'guest'}
                          session={session}
                        /><OwnershipPanel key={session?.token ?? 'guest'} session={session} /></>
                      : item.path === '/centres'
                      ? <CentrePage
                          key={session?.token ?? 'guest'}
                          session={session}
                        />
                      : item.path === '/phoenix'
        ? <PhoenixPage session={session} />
        : <PendingPage title={item.name} />
                }
              />

            ))}

            <Route
              path="*"
              element={<PendingPage title="Page Not Found" />}
            />

          </Routes>

          <footer className="mt-10 border-t border-slate-800 py-5 text-center text-xs tracking-widest text-slate-500">
            GHOST PAPER | SYNTAX SQUAD | HACKATHON PROTOTYPE
          </footer>

        </main>

      </div>

    </div>
  )
}


// Main React application

export default function App() {

  return (
    <BrowserRouter>

      <DashboardLayout />

    </BrowserRouter>
  )
}