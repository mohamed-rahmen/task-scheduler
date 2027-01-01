import {useEffect, useRef} from 'react'
import {
    Activity,
    CircleCheck,
    CircleX,
    Clock,
    Download,
    X,
} from 'lucide-react'

import type {Job} from '../types'
import {getDownloadUrl} from '../api'

interface JobInspectorProps {
    job: Job
    onClose: () => void
}

export default function JobInspector({
                                         job,
                                         onClose,
                                     }: JobInspectorProps) {
    const dialogRef = useRef<HTMLDialogElement>(null)

    useEffect(() => {
        const dialog = dialogRef.current

        if (dialog && !dialog.open) {
            dialog.showModal()
        }
    }, [])

    const processed =
        job.completed_images + job.failed_images

    const currentStage =
        job.status === 'pending'
            ? 0
            : job.status === 'running'
                ? 1
                : 2

    const stages = [
        {label: 'Queued', Icon: Clock},
        {label: 'Processing', Icon: Activity},
        {
            label: job.status === 'failed' ? 'Failed' : 'Completed',
            Icon: job.status === 'failed' ? CircleX : CircleCheck,
        },
    ]

    return (
        <dialog
            ref={dialogRef}
            className="job-inspector"
            aria-labelledby="inspector-title"
            onClose={onClose}
        >
            <div className="inspector-header">
                <h2 id="inspector-title">Job Inspector</h2>

                <button
                    type="button"
                    className="inspector-close"
                    aria-label="Close job inspector"
                    onClick={() => dialogRef.current?.close()}
                >
                    <X size={22}/>
                </button>
            </div>

            <div className="inspector-identity">
        <span className={`status-badge ${job.status}`}>
          {job.status}
        </span>

                <p>{job.job_id}</p>
            </div>

            <div className="inspector-stages">
                {stages.map(({label, Icon}, index) => (
                    <div
                        key={label}
                        className={`inspector-stage ${
                            index === currentStage ? 'current' : ''
                        } ${
                            job.status === 'failed' &&
                            index === currentStage ? 'failed' : ''
                        }`}
                    >
                        <Icon size={24}/>
                        <span>{label}</span>
                    </div>
                ))}
            </div>

            <div className="inspector-progress">
                <div>
                    <span>Images Processed</span>
                    <strong>{processed} / {job.total_images}</strong>
                </div>

                <progress
                    className={`progress-bar ${job.status}`}
                    value={processed}
                    max={Math.max(job.total_images, 1)}
                    aria-label="Job processing progress"
                />
            </div>

            <div className="inspector-metrics">
                <div>
                    <span>Completed Images</span>
                    <strong>{job.completed_images}</strong>
                </div>

                <div>
                    <span>Failed Images</span>
                    <strong>{job.failed_images}</strong>
                </div>

                <div>
                    <span>Duration</span>
                    <strong>
                        {job.duration === null
                            ? '—'
                            : `${job.duration.toFixed(2)}s`}
                    </strong>
                </div>
            </div>

            {job.error && (
                <p className="error">{job.error}</p>
            )}

            {job.status === 'completed' && (
                <a
                    className="download-button inspector-download"
                    href={getDownloadUrl(job.job_id)}
                >
                    <Download size={18}/>
                    Download Results
                </a>
            )}
        </dialog>
    )
}