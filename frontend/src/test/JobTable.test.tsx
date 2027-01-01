import {describe, expect, it} from 'vitest'
import {render, screen} from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import JobTable from '../components/JobTable'
import type {Job} from '../types'

const jobs: Job[] = [
    {
        job_id: 'oldest000001-pending',
        status: 'pending',
        total_images: 2,
        completed_images: 0,
        failed_images: 0,
        duration: null,
        error: null,
    },
    {
        job_id: 'middle000002-running',
        status: 'running',
        total_images: 4,
        completed_images: 2,
        failed_images: 0,
        duration: null,
        error: null,
    },
    {
        job_id: 'newest000003-completed',
        status: 'completed',
        total_images: 3,
        completed_images: 3,
        failed_images: 0,
        duration: 0.5,
        error: null,
    },
]

describe('JobTable', () => {
    it('renders all jobs', () => {
        render(<JobTable jobs={jobs}/>)

        expect(
            screen.getByText('Showing 3 of 3 jobs'),
        ).toBeInTheDocument()
    })

    it('displays newest jobs first', () => {
        render(<JobTable jobs={jobs}/>)

        const rows = screen.getAllByRole('row')

        expect(rows[1]).toHaveTextContent('newest000003')
    })

    it('searches by job ID', async () => {
        const user = userEvent.setup()

        render(<JobTable jobs={jobs}/>)

        await user.type(
            screen.getByRole('searchbox'),
            'middle000002',
        )

        expect(
            screen.getByText('Showing 1 of 3 jobs'),
        ).toBeInTheDocument()

        expect(
            screen.queryByText('newest000003...'),
        ).not.toBeInTheDocument()
    })

    it('filters jobs by status', async () => {
        const user = userEvent.setup()

        render(<JobTable jobs={jobs}/>)

        await user.selectOptions(
            screen.getByRole('combobox'),
            'completed',
        )

        expect(
            screen.getByText('Showing 1 of 3 jobs'),
        ).toBeInTheDocument()

        expect(
            screen.getByText('newest000003...'),
        ).toBeInTheDocument()
    })

    it('offers downloads only for completed jobs', () => {
        render(<JobTable jobs={jobs}/>)

        const links = screen.getAllByRole('link', {
            name: 'Download ZIP',
        })

        expect(links).toHaveLength(1)

        expect(links[0]).toHaveAttribute(
            'href',
            '/api/jobs/newest000003-completed/download',
        )
    })

    it('displays image processing progress', () => {
        render(<JobTable jobs={jobs}/>)

        const progress = screen.getByRole('progressbar', {
            name: 'Images processed for middle000002-running',
        })

        expect(progress).toHaveAttribute('value', '2')
        expect(progress).toHaveAttribute('max', '4')
    })

    it('handles an empty job list', () => {
        render(<JobTable jobs={[]}/>)

        expect(
            screen.getByText('No jobs submitted yet.'),
        ).toBeInTheDocument()
    })
})