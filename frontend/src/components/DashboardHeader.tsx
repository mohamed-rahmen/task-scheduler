import {Activity, Layers, Moon, Sun} from 'lucide-react'
import type {Health} from '../types'
import type {Theme} from '../hooks/useTheme'

interface DashboardHeaderProps {
    health: Health | null
    loading: boolean
    error: string | null
    theme: Theme
    toggleTheme: () => void
}

export default function DashboardHeader({
                                            health,
                                            loading,
                                            error,
                                            theme,
                                            toggleTheme,
                                        }: DashboardHeaderProps) {
    const online =
        !loading && !error && health?.status === 'ok'

    const statusText = loading
        ? 'Connecting...'
        : online
            ? 'Live Monitoring'
            : 'Connection Issue'

    const themeLabel =
        theme === 'dark'
            ? 'Switch to light mode'
            : 'Switch to dark mode'

    return (
        <header className="dashboard-header">
            <div className="header-brand">
                <div className="brand-icon">
                    <Layers size={28}/>
                </div>

                <div>
                    <h1>TaskFlow</h1>
                    <p>Distributed Task Scheduling & Execution Engine</p>
                </div>
            </div>

            <div className="header-actions">
                <button
                    type="button"
                    className="theme-toggle"
                    onClick={toggleTheme}
                    aria-label={themeLabel}
                    title={themeLabel}
                >
                    {theme === 'dark'
                        ? <Sun size={20}/>
                        : <Moon size={20}/>}
                </button>

                <div
                    className={`live-indicator ${
                        online ? 'online' : 'offline'
                    }`}
                    role="status"
                >
                    <Activity size={16}/>
                    <span>{statusText}</span>
                </div>
            </div>
        </header>
    )
}