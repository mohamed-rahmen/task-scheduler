import type {Health, Job, Resources} from './types'

const API_BASE = '/api'

async function request<T>(
    path: string,
    options?: RequestInit,
): Promise<T> {
    const response = await fetch(`${API_BASE}${path}`, options)

    if (!response.ok) {
        const message = await response.text()
        let detail: unknown
        try {
            detail = (JSON.parse(message) as {detail?: unknown}).detail
        } catch {
            // A proxy may return plain text or an HTML error page.
        }
        throw new Error(typeof detail === 'string' ? detail : `Request failed (HTTP ${response.status})`)
    }

    return response.json() as Promise<T>
}

export function getHealth(): Promise<Health> {
    return request<Health>('/health')
}

export function getResources(): Promise<Resources> {
    return request<Resources>('/system/resources')
}

export function getJobs(): Promise<Job[]> {
    return request<Job[]>('/jobs')
}

export function getJob(jobId: string): Promise<Job> {
    return request<Job>(`/jobs/${encodeURIComponent(jobId)}`)
}

export function submitImages(files: File[]): Promise<Job> {
    const formData = new FormData()

    for (const file of files) {
        formData.append('files', file)
    }

    return request<Job>('/jobs/images', {
        method: 'POST',
        headers: {'X-TaskFlow-Demo': '1'},
        body: formData,
    })
}

export function submitDemo(): Promise<Job> {
    return request<Job>('/jobs/demo', {
        method: 'POST',
        headers: {'X-TaskFlow-Demo': '1'},
    })
}

export function getDownloadUrl(jobId: string): string {
    return `${API_BASE}/jobs/${encodeURIComponent(jobId)}/download`
}