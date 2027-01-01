import {
    Activity,
    CircleCheck,
    CircleX,
    Clock,
    Layers,
} from 'lucide-react'
import type {Job} from '../types'

interface DashboardStatsProps {
    jobs: Job[]
}

export default function DashboardStats({
                                           jobs,
                                       }: DashboardStatsProps) {
    const completedJobs = jobs.filter(
        (job) => job.status === 'completed',
    )

    const running = jobs.filter(
        (job) => job.status === 'running',
    ).length

    const pending = jobs.filter(
        (job) => job.status === 'pending',
    ).length

    const failed = jobs.filter(
        (job) => job.status === 'failed',
    ).length

    const completed = completedJobs.length
    const finished = completed + failed

    const imagesCompleted = jobs.reduce(
        (total, job) => total + job.completed_images,
        0,
    )

    const completionRate =
        finished > 0
            ? `${((completed / finished) * 100).toFixed(1)}%`
            : '—'

    const durations = completedJobs
        .map((job) => job.duration)
        .filter((value): value is number => value !== null)

    const averageDuration =
        durations.length > 0
            ? `${(
                durations.reduce((sum, value) => sum + value, 0) /
                durations.length
            ).toFixed(2)}s`
            : '—'

    const cards = [
        {label: 'Total Jobs', value: jobs.length, Icon: Layers},
        {label: 'Completed', value: completed, Icon: CircleCheck},
        {label: 'Running', value: running, Icon: Activity},
        {label: 'Pending', value: pending, Icon: Clock},
        {label: 'Failed', value: failed, Icon: CircleX},
    ]

    return (
        <>
            <section className="stats">
                {cards.map(({label, value, Icon}) => (
                    <div className="stat-card" key={label}>
                        <div className="stat-heading">
                            <h3>{label}</h3>
                            <Icon size={20}/>
                        </div>

                        <strong>{value}</strong>
                    </div>
                ))}
            </section>

            <section className="performance-summary">
                <div className="performance-metric">
                    <h3>Images Completed</h3>
                    <strong>{imagesCompleted}</strong>
                </div>

                <div className="performance-metric">
                    <h3>Job Completion Rate</h3>
                    <strong>{completionRate}</strong>
                </div>

                <div className="performance-metric">
                    <h3>Avg. Completed Job Duration</h3>
                    <strong>{averageDuration}</strong>
                </div>
            </section>
        </>
    )
}