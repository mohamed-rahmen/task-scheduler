export type JobStatus =
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'

export interface Job {
  job_id: string
  total_images: number
  status: JobStatus
  completed_images: number
  failed_images: number
  duration: number | null
  error: string | null
}

export interface Health {
  status: string
  service: string
  demo_mode?: boolean
}

export interface Resources {
  max_processes: number
  max_threads: number
}