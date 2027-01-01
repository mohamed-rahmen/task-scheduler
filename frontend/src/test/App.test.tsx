import {
    afterEach,
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest'

import {
    act,
    cleanup,
    render,
    screen,
} from '@testing-library/react'

import App from '../App'
import {getHealth, getResources, getJobs} from '../api'
import type {Job} from '../types'

vi.mock('../api', () => ({
    getHealth: vi.fn(),
    getResources: vi.fn(),
    getJobs: vi.fn(),
    submitImages: vi.fn(),
    submitDemo: vi.fn(),
    getDownloadUrl: (id: string) =>
        `/api/jobs/${id}/download`,
}))

const job: Job = {
    job_id: 'test-job-123',
    status: 'completed',
    total_images: 1,
    completed_images: 1,
    failed_images: 0,
    duration: 0.5,
    error: null,
}

async function advanceTime(milliseconds: number) {
    await act(async () => {
        await vi.advanceTimersByTimeAsync(milliseconds)
    })
}

describe('App', () => {
    beforeEach(() => {
        vi.useFakeTimers()
        vi.clearAllMocks()

        vi.mocked(getHealth).mockResolvedValue({
            status: 'ok',
            service: 'TaskFlow',
        })

        vi.mocked(getResources).mockResolvedValue({
            max_processes: 3,
            max_threads: 8,
        })

        vi.mocked(getJobs).mockResolvedValue([job])
    })

    afterEach(() => {
        cleanup()
        vi.useRealTimers()
    })

    it('loads and displays dashboard data', async () => {
        render(<App/>)

        await advanceTime(0)

        expect(
            screen.getByText('Live Monitoring'),
        ).toBeInTheDocument()

        expect(
            screen.getByText('Showing 1 of 1 jobs'),
        ).toBeInTheDocument()
    })

    it('refreshes jobs automatically', async () => {
        vi.mocked(getJobs)
            .mockResolvedValueOnce([job])
            .mockResolvedValue([
                job,
                {...job, job_id: 'second-job'},
            ])

        render(<App/>)

        await advanceTime(0)

        expect(
            screen.getByText('Showing 1 of 1 jobs'),
        ).toBeInTheDocument()

        await advanceTime(2000)

        expect(
            screen.getByText('Showing 2 of 2 jobs'),
        ).toBeInTheDocument()
    })

    it('recovers after a temporary API failure', async () => {
        vi.mocked(getJobs).mockRejectedValueOnce(
            new Error('Server unavailable'),
        )

        render(<App/>)

        await advanceTime(0)

        expect(
            screen.getByText('Server unavailable'),
        ).toBeInTheDocument()

        await advanceTime(2000)

        expect(
            screen.queryByText('Server unavailable'),
        ).not.toBeInTheDocument()

        expect(
            screen.getByText('Live Monitoring'),
        ).toBeInTheDocument()
    })

    it('stops polling when unmounted', async () => {
        const {unmount} = render(<App/>)

        await advanceTime(0)

        expect(getJobs).toHaveBeenCalledTimes(1)

        unmount()

        await advanceTime(6000)

        expect(getJobs).toHaveBeenCalledTimes(1)
    })
})