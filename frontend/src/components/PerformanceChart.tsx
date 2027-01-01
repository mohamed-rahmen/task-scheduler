import {Activity} from 'lucide-react'
import type {Job} from '../types'

interface PerformanceChartProps {
    jobs: Job[]
}

export default function PerformanceChart({
                                             jobs,
                                         }: PerformanceChartProps) {
    const samples = jobs
        .filter(
            (job): job is Job & { duration: number } =>
                job.status === 'completed' &&
                job.duration !== null &&
                Number.isFinite(job.duration) &&
                job.duration >= 0,
        )
        .slice(-12)

    const maxDuration = Math.max(
        0.1,
        Math.ceil(
            Math.max(0, ...samples.map((job) => job.duration)) * 10,
        ) / 10,
    )

    return (
        <section className="performance-chart">
            <div className="chart-header">
                <div>
                    <h2>Execution Performance</h2>
                    <p>Latest {samples.length} completed jobs</p>
                </div>

                <Activity size={22}/>
            </div>

            {samples.length === 0 ? (
                <p className="empty-state">
                    No execution data available yet.
                </p>
            ) : (
                <div className="chart-scroll">
                    <div className="chart-layout">
                        <div className="chart-axis">
                            <span>{maxDuration.toFixed(2)}s</span>
                            <span>{(maxDuration / 2).toFixed(2)}s</span>
                            <span>0s</span>
                        </div>

                        <div className="chart-plot">
                            <div className="chart-gridlines">
                                <div/>
                                <div/>
                                <div/>
                            </div>

                            <div
                                className="chart-bars"
                                style={{
                                    gridTemplateColumns:
                                        `repeat(${samples.length}, minmax(0, 1fr))`,
                                }}
                            >
                                {samples.map((job) => (
                                    <div
                                        className="chart-column"
                                        key={job.job_id}
                                        title={`${job.job_id}: ${job.duration.toFixed(2)}s`}
                                    >
                                        <div className="chart-bar-area">
                                            <div
                                                className="chart-bar"
                                                style={{
                                                    height:
                                                        `${(job.duration / maxDuration) * 100}%`,
                                                }}
                                            >
                        <span className="chart-value">
                          {job.duration.toFixed(2)}
                        </span>
                                            </div>
                                        </div>

                                        <span className="chart-job-label">
                      {job.job_id.slice(0, 4)}
                    </span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </section>
    )
}