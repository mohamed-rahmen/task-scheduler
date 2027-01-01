import {describe, expect, it, vi} from 'vitest'
import {
    render,
    screen,
    within,
    waitFor,
} from '@testing-library/react'

import userEvent from '@testing-library/user-event'

import JobInspector from '../components/JobInspector'
import JobTable from '../components/JobTable'
import type {Job} from '../types'

const completedJob: Job = {
    job_id: 'inspector-test-job',
    status: 'completed',
    total_images: 2,
    completed_images: 2,
    failed_images: 0,
    duration: 0.45,
    error: null,
}

const runningJob: Job = {
    ...completedJob,
    status: 'running',
    completed_images: 1,
    duration: null,
}

describe('JobInspector', () => {
    it('displays completed job details', () => {
        render(
            <JobInspector
                job={completedJob}
                onClose={vi.fn()}
            />,
        )

        const dialog = screen.getByRole('dialog')

        expect(
            within(dialog).getByText('0.45s'),
        ).toBeInTheDocument()

        expect(
            within(dialog).getByRole('progressbar'),
        ).toHaveAttribute('value', '2')

        expect(
            within(dialog).getByRole('link', {
                name: 'Download Results',
            }),
        ).toHaveAttribute(
            'href',
            '/api/jobs/inspector-test-job/download',
        )
    })

    it('displays running progress without download link', () => {
        render(
            <JobInspector
                job={runningJob}
                onClose={vi.fn()}
            />,
        )

        expect(
            screen.getByText('Processing').closest('.inspector-stage'),
        ).toHaveClass('current')

        expect(
            screen.getByRole('progressbar'),
        ).toHaveAttribute('value', '1')

        expect(
            screen.queryByRole('link', {
                name: 'Download Results',
            }),
        ).not.toBeInTheDocument()
    })

    it('displays processing errors', () => {
        render(
            <JobInspector
                job={{
                    ...completedJob,
                    status: 'failed',
                    completed_images: 1,
                    failed_images: 1,
                    error: 'Processing failed',
                }}
                onClose={vi.fn()}
            />,
        )

        expect(
            screen.getByText('Processing failed'),
        ).toBeInTheDocument()
    })

    it('updates selected job details when jobs change', async () => {
        const user = userEvent.setup()

        const {rerender} = render(
            <JobTable jobs={[runningJob]}/>,
        )

        await user.click(
            screen.getByRole('button', {
                name: 'Inspect job inspector-test-job',
            }),
        )

        const dialog = screen.getByRole('dialog')

        expect(
            within(dialog).getByRole('progressbar'),
        ).toHaveAttribute('value', '1')

        rerender(<JobTable jobs={[completedJob]}/>)

        expect(
            within(dialog).getByRole('progressbar'),
        ).toHaveAttribute('value', '2')

        expect(
            within(dialog).getByRole('link', {
                name: 'Download Results',
            }),
        ).toBeInTheDocument()
    })

    it('closes the job inspector', async () => {
        const user = userEvent.setup()

        render(<JobTable jobs={[completedJob]}/>)

        await user.click(
            screen.getByRole('button', {
                name: 'Inspect job inspector-test-job',
            }),
        )

        await user.click(
            screen.getByRole('button', {
                name: 'Close job inspector',
            }),
        )

        await waitFor(() => {
            expect(
                screen.queryByText('Job Inspector'),
            ).not.toBeInTheDocument()
        })
    })
})