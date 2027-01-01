import {useEffect, useState} from 'react'
import {getHealth, getResources, getJobs} from './api'
import type {Health, Resources, Job} from './types'
import {useTheme} from './hooks/useTheme'

import DashboardHeader from './components/DashboardHeader'
import DashboardStats from './components/DashboardStats'
import DashboardFooter from './components/DashboardFooter'
import PerformanceChart from './components/PerformanceChart'
import UploadForm from './components/UploadForm'
import JobTable from './components/JobTable'

import './App.css'
import './theme.css'

function App() {
    const {theme, toggleTheme} = useTheme()

    const [health, setHealth] = useState<Health | null>(null)
    const [resources, setResources] = useState<Resources | null>(null)
    const [jobs, setJobs] = useState<Job[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        let active = true
        let timer: number | undefined
        let refreshDelay = 2000

        async function loadDashboard() {
            try {
                const [healthData, resourcesData, jobsData] =
                    await Promise.all([
                        getHealth(),
                        getResources(),
                        getJobs(),
                    ])

                if (!active) return

                refreshDelay = healthData.demo_mode ? 5000 : 2000
                setHealth(healthData)
                setResources(resourcesData)
                setJobs(jobsData)
                setError(null)
            } catch (err) {
                if (!active) return

                setError(
                    err instanceof Error ? err.message : 'Unknown error',
                )
            } finally {
                if (active) {
                    setLoading(false)

                    timer = window.setTimeout(() => {
                        void loadDashboard()
                    }, refreshDelay)
                }
            }
        }

        void loadDashboard()

        return () => {
            active = false
            window.clearTimeout(timer)
        }
    }, [])

    return (
        <main className="dashboard">
            <DashboardHeader
                health={health}
                loading={loading}
                error={error}
                theme={theme}
                toggleTheme={toggleTheme}
            />

            {loading && <p>Loading dashboard...</p>}

            {error && <p className="error">{error}</p>}

            {!loading && !error && (
                <>
                    <section className="system-status">
                        <h2>System Status</h2>

                        <p>
                            API: {health?.status === 'ok' ? 'Online' : 'Offline'}
                        </p>

                        <p>Max Processes: {resources?.max_processes}</p>
                        <p>Max Threads: {resources?.max_threads}</p>
                    </section>

                    <DashboardStats jobs={jobs}/>

                    <PerformanceChart jobs={jobs}/>

                    <UploadForm demoMode={health?.demo_mode === true}/>

                    <JobTable jobs={jobs}/>
                </>
            )}

            <DashboardFooter/>
        </main>
    )
}

export default App