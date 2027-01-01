import {useState} from 'react'
import {Download} from 'lucide-react'
import type {Job, JobStatus} from '../types'
import {getDownloadUrl} from '../api'
import JobInspector from './JobInspector'

interface JobTableProps {
    jobs: Job[]
}

type StatusFilter = JobStatus | 'all'

export default function JobTable({jobs}: JobTableProps) {
    const [search, setSearch] = useState('')
    const [statusFilter, setStatusFilter] =
        useState<StatusFilter>('all')

    const [selectedJobId, setSelectedJobId] =
        useState<string | null>(null)

    const selectedJob = jobs.find(
        (job) => job.job_id === selectedJobId,
    )

    const filteredJobs = jobs
        .filter((job) => {
            const matchesSearch = job.job_id
                .toLowerCase()
                .includes(search.trim().toLowerCase())

            const matchesStatus =
                statusFilter === 'all' || job.status === statusFilter

            return matchesSearch && matchesStatus
        })
        .reverse()

    return (
        <section className="jobs-panel">
            <h2>Jobs</h2>

            <div className="table-toolbar">
                <input
                    type="search"
                    className="search-input"
                    placeholder="Search by Job ID..."
                    aria-label="Search by Job ID"
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                />

                <select
                    className="status-filter"
                    aria-label="Filter by status"
                    value={statusFilter}
                    onChange={(event) =>
                        setStatusFilter(event.target.value as StatusFilter)
                    }
                >
                    <option value="all">All Statuses</option>
                    <option value="completed">Completed</option>
                    <option value="running">Running</option>
                    <option value="pending">Pending</option>
                    <option value="failed">Failed</option>
                </select>

                <span className="results-count">
          Showing {filteredJobs.length} of {jobs.length} jobs
        </span>
            </div>

            {filteredJobs.length === 0 ? (
                <p className="empty-state">
                    {jobs.length === 0
                        ? 'No jobs submitted yet.'
                        : 'No matching jobs found.'}
                </p>
            ) : (
                <div className="table-container">
                    <table className="jobs-table">
                        <thead>
                        <tr>
                            <th>Job ID</th>
                            <th>Status</th>
                            <th>Images Processed</th>
                            <th>Failed Images</th>
                            <th>Duration</th>
                            <th>Results</th>
                        </tr>
                        </thead>

                        <tbody>
                        {filteredJobs.map((job) => (
                            <tr key={job.job_id}>
                                <td className="job-id">
                                    <button
                                        type="button"
                                        className="job-details-button"
                                        title={job.job_id}
                                        aria-label={`Inspect job ${job.job_id}`}
                                        onClick={() =>
                                            setSelectedJobId(job.job_id)
                                        }
                                    >
                                        {job.job_id.slice(0, 12)}...
                                    </button>
                                </td>

                                <td>
                    <span
                        className={`status-badge ${job.status}`}
                        title={job.error ?? undefined}
                    >
                      {job.status}
                    </span>
                                </td>

                                <td>
                                    <div className="job-progress">
                      <span>
                        {job.completed_images + job.failed_images}
                          {' / '}
                          {job.total_images}
                      </span>

                                        <progress
                                            className={`progress-bar ${job.status}`}
                                            value={
                                                job.completed_images + job.failed_images
                                            }
                                            max={Math.max(job.total_images, 1)}
                                            aria-label={`Images processed for ${job.job_id}`}
                                        />
                                    </div>
                                </td>

                                <td>{job.failed_images}</td>

                                <td>
                                    {job.duration === null
                                        ? '—'
                                        : `${job.duration.toFixed(2)}s`}
                                </td>

                                <td>
                                    {job.status === 'completed' ? (
                                        <a
                                            className="download-button"
                                            href={getDownloadUrl(job.job_id)}
                                        >
                                            <Download size={14}/>
                                            Download ZIP
                                        </a>
                                    ) : (
                                        '—'
                                    )}
                                </td>
                            </tr>
                        ))}
                        </tbody>
                    </table>
                </div>
            )}

            {selectedJob && (
                <JobInspector
                    job={selectedJob}
                    onClose={() => setSelectedJobId(null)}
                />
            )}
        </section>
    )
}