import {describe, expect, it} from 'vitest'
import {render, screen} from '@testing-library/react'

import PerformanceChart from '../components/PerformanceChart'
import type {Job, JobStatus} from '../types'

function createJob(
    id: string,
    duration: number | null,
    status: JobStatus = 'completed',
): Job {
    return {
        job_id: id,
        status,
        total_images: 1,
        completed_images: status === 'completed' ? 1 : 0,
        failed_images: status === 'failed' ? 1 : 0,
        duration,
        error: null,
    }
}

describe('PerformanceChart', () => {
    it('renders execution durations with proportional bars', () => {
        render(
            <PerformanceChart
                jobs={[
                    createJob('first-job', 0.25),
                    createJob('second-job', 0.5),
                ]}
            />,
        )

        expect(
            screen.getByText('Latest 2 completed jobs'),
        ).toBeInTheDocument()

        const firstBar = screen
            .getByTitle('first-job: 0.25s')
            .querySelector('.chart-bar')

        const secondBar = screen
            .getByTitle('second-job: 0.50s')
            .querySelector('.chart-bar')

        expect(firstBar).toHaveStyle({height: '50%'})
        expect(secondBar).toHaveStyle({height: '100%'})
    })

    it('displays only the latest 12 completed jobs', () => {
        const jobs = Array.from(
            {length: 15},
            (_, index) => createJob(`job-${index}`, 1),
        )

        render(<PerformanceChart jobs={jobs}/>)

        expect(
            screen.getByText('Latest 12 completed jobs'),
        ).toBeInTheDocument()

        expect(
            screen.queryByTitle('job-0: 1.00s'),
        ).not.toBeInTheDocument()

        expect(
            screen.getByTitle('job-14: 1.00s'),
        ).toBeInTheDocument()
    })

    it('ignores unfinished jobs and invalid durations', () => {
        render(
            <PerformanceChart
                jobs={[
                    createJob('valid', 0.5),
                    createJob('pending', null, 'pending'),
                    createJob('running', null, 'running'),
                    createJob('failed', 2, 'failed'),
                    createJob('missing-duration', null),
                    createJob('invalid-duration', NaN),
                ]}
            />,
        )

        expect(
            screen.getByText('Latest 1 completed jobs'),
        ).toBeInTheDocument()
    })

    it('handles missing execution data', () => {
        render(<PerformanceChart jobs={[]}/>)

        expect(
            screen.getByText('No execution data available yet.'),
        ).toBeInTheDocument()
    })
})