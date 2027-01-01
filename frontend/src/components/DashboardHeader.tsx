import {Activity, Layers} from 'lucide-react'
import type {Health} from '../types'

interface DashboardHeaderProps {
    health: Health | null
    loading: boolean
    error: string | null
}

export default function DashboardHeader({
                                            health,
                                            loading,
                                            error,
                                        }: DashboardHeaderProps) {
    const online =
        !loading && !error && health?.status === 'ok'

    const statusText = loading
        ? 'Connecting...'
        : online
            ? 'Live Monitoring'
            : 'Connection Issue'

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

            <div
                className={`live-indicator ${
                    online ? 'online' : 'offline'
                }`}
                role="status"
            >
                <Activity size={16}/>
                <span>{statusText}</span>
            </div>
        </header>
    )
}