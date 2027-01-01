import {useRef, useState} from 'react'
import type {FormEvent, DragEvent} from 'react'
import {CloudUpload, Send} from 'lucide-react'
import {submitDemo, submitImages} from '../api'

export default function UploadForm({demoMode = false}: {demoMode?: boolean}) {
    const maxFiles = demoMode ? 4 : 64
    const inputRef = useRef<HTMLInputElement>(null)

    const [files, setFiles] = useState<File[]>([])
    const [dragging, setDragging] = useState(false)
    const [submitting, setSubmitting] = useState(false)
    const [message, setMessage] = useState<string | null>(null)
    const [error, setError] = useState<string | null>(null)

    function selectFiles(selected: File[]) {
        setMessage(null)
        setError(null)

        if (selected.some((file) => !/\.(png|jpe?g)$/i.test(file.name))) {
            setFiles([])
            setError('Only PNG and JPEG images are supported.')
            return
        }

        if (selected.length > maxFiles) {
            setFiles([])
            setError(`A job can contain up to ${maxFiles} images.`)
            return
        }

        if (demoMode && (selected.some((file) => file.size > 3 * 1024 * 1024) ||
            selected.reduce((total, file) => total + file.size, 0) > 10 * 1024 * 1024)) {
            setFiles([])
            setError('Demo limit: 3 MiB per image and 10 MiB total.')
            return
        }
        setFiles(selected)
    }

    function handleDrop(event: DragEvent<HTMLButtonElement>) {
        event.preventDefault()
        setDragging(false)

        if (submitting) return

        selectFiles(Array.from(event.dataTransfer.files))
    }

    async function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault()

        if (files.length === 0 || submitting) return

        setSubmitting(true)
        setMessage(null)
        setError(null)

        try {
            const job = await submitImages(files)

            setMessage(`Job submitted successfully: ${job.job_id}`)
            setFiles([])
        } catch (err) {
            setError(
                err instanceof Error ? err.message : 'Upload failed',
            )
        } finally {
            setSubmitting(false)
        }
    }

    async function handleSample() {
        if (submitting) return
        setSubmitting(true)
        setError(null)
        setMessage(null)
        try {
            const job = await submitDemo()
            setMessage(`Sample job submitted successfully: ${job.job_id}`)
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Sample submission failed')
        } finally {
            setSubmitting(false)
        }
    }

    return (
        <section className="upload-panel">
            <h2>Submit New Job</h2>
            {demoMode && (
                <p>Public demo · Jobs and results are scoped to this browser session and expire after one hour.
                    Upload only non-sensitive images, or try the built-in samples.</p>
            )}

            <form className="upload-form" onSubmit={handleSubmit}>
                <input
                    ref={inputRef}
                    type="file"
                    accept=".png,.jpg,.jpeg"
                    multiple
                    hidden
                    aria-label="Choose images"
                    disabled={submitting}
                    onChange={(event) => {
                        selectFiles(Array.from(event.target.files ?? []))
                        event.target.value = ''
                    }}
                />

                <button
                    className={`drop-zone ${dragging ? 'dragging' : ''}`}
                    type="button"
                    disabled={submitting}
                    onClick={() => inputRef.current?.click()}
                    onDragOver={(event) => {
                        event.preventDefault()
                        setDragging(true)
                    }}
                    onDragLeave={() => setDragging(false)}
                    onDrop={handleDrop}
                >
                    <CloudUpload size={36}/>

                    <strong>Drag & Drop Images</strong>

                    <span>or click to browse files</span>

                    <small>{demoMode
                        ? 'PNG, JPEG — up to 4 images, 3 MiB each, 4 megapixels each, 10 MiB total'
                        : 'PNG, JPG, JPEG — up to 64 images'}</small>
                </button>

                {files.length > 0 && (
                    <ul className="selected-files">
                        {files.slice(0, 5).map((file, index) => (
                            <li key={`${file.name}-${index}`}>
                                {file.name}
                            </li>
                        ))}

                        {files.length > 5 && (
                            <li>+ {files.length - 5} more images</li>
                        )}
                    </ul>
                )}

                <div className="upload-actions">
          <span className="file-count">
            {files.length} image(s) selected
          </span>

                    {files.length > 0 && (
                        <button
                            className="clear-button"
                            type="button"
                            disabled={submitting}
                            onClick={() => setFiles([])}
                        >
                            Clear
                        </button>
                    )}

                    {demoMode && (
                        <button className="clear-button" type="button" disabled={submitting}
                                onClick={() => void handleSample()}>
                            Try Sample Images
                        </button>
                    )}
                    <button
                        className="submit-button"
                        type="submit"
                        disabled={files.length === 0 || submitting}
                    >
                        <Send size={16}/>
                        {submitting ? 'Submitting...' : 'Submit Job'}
                    </button>
                </div>
            </form>

            {message && (
                <p className="success-message" role="status">
                    {message}
                </p>
            )}

            {error && (
                <p className="error" role="alert">
                    {error}
                </p>
            )}
        </section>
    )
}