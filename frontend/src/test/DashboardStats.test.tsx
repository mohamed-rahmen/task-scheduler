import {describe, expect, it} from 'vitest'
import {render, screen} from '@testing-library/react'

import DashboardStats from '../components/DashboardStats'
import type {Job} from '../types'

const jobs: Job[] = [
    {
        job_id: 'job-1',
        status: 'completed',
        total_images: 3,
        completed_images: 3,
        failed_images: 0,
        duration: 2,
        error: null,
    },
    {
        job_id: 'job-2',
        status: 'completed',
        total_images: 2,
        completed_images: 2,
        failed_images: 0,
        duration: 4,
        error: null,
    },
    {
        job_id: 'job-3',
        status: 'failed',
        total_images: 2,
        completed_images: 1,
        failed_images: 1,
        duration: 10,
        error: 'Processing failed',
    },
    {
        job_id: 'job-4',
        status: 'running',
        total_images: 5,
        completed_images: 2,
        failed_images: 0,
        duration: null,
        error: null,
    },
    {
        job_id: 'job-5',
        status: 'pending',
        total_images: 1,
        completed_images: 0,
        failed_images: 0,
        duration: null,
        error: null,
    },
]

describe('DashboardStats', () => {
    it('calculates job counts by status', () => {
        render(<DashboardStats jobs={jobs}/>)

        const expected = [
            ['Total Jobs', 5],
            ['Completed', 2],
            ['Running', 1],
            ['Pending', 1],
            ['Failed', 1],
        ] as const

        for (const [label, count] of expected) {
            const card = screen.getByText(label).closest('.stat-card')

            expect(
                card?.querySelector('strong'),
            ).toHaveTextContent(String(count))
        }
    })

    it('calculates total completed images', () => {
        render(<DashboardStats jobs={jobs}/>)

        const metric =
            screen.getByText('Images Completed').parentElement

        expect(
            metric?.querySelector('strong'),
        ).toHaveTextContent('8')
    })

    it('calculates completion rate using finished jobs', () => {
        render(<DashboardStats jobs={jobs}/>)

        expect(
            screen.getByText('66.7%'),
        ).toBeInTheDocument()
    })

    it('calculates average duration of completed jobs', () => {
        render(<DashboardStats jobs={jobs}/>)

        expect(
            screen.getByText('3.00s'),
        ).toBeInTheDocument()
    })

    it('handles an empty dashboard without invalid metrics', () => {
        render(<DashboardStats jobs={[]}/>)

        expect(screen.getAllByText('—')).toHaveLength(2)
        expect(screen.queryByText('NaN')).not.toBeInTheDocument()
    })
})