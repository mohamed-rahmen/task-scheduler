import {useEffect, useState} from 'react'
import {getHealth, getResources, getJobs} from './api'
import type {Health, Resources, Job} from './types'

import DashboardHeader from './components/DashboardHeader'
import DashboardStats from './components/DashboardStats'
import UploadForm from './components/UploadForm'
import JobTable from './components/JobTable'
import DashboardFooter from './components/DashboardFooter'
import './App.css'

function App() {
    const [health, setHealth] = useState<Health | null>(null)
    const [resources, setResources] = useState<Resources | null>(null)
    const [jobs, setJobs] = useState<Job[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        let active = true
        let timer: number | undefined

        async function loadDashboard() {
            try {
                const [healthData, resourcesData, jobsData] =
                    await Promise.all([
                        getHealth(),
                        getResources(),
                        getJobs(),
                    ])

                if (!active) return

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
                    }, 2000)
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

                    <UploadForm/>

                    <JobTable jobs={jobs}/>
                </>
            )}
            <DashboardFooter />
        </main>
    )
}

export default App