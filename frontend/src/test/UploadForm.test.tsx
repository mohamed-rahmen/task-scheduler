import {beforeEach, describe, expect, it, vi} from 'vitest'
import {fireEvent, render, screen} from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import UploadForm from '../components/UploadForm'
import {submitDemo, submitImages} from '../api'
import type {Job} from '../types'

vi.mock('../api', () => ({
    submitImages: vi.fn(),
    submitDemo: vi.fn(),
}))

const submittedJob: Job = {
    job_id: 'test-job-123',
    status: 'pending',
    total_images: 1,
    completed_images: 0,
    failed_images: 0,
    duration: null,
    error: null,
}

function createImage(name = 'photo.png') {
    return new File(['image'], name, {
        type: 'image/png',
    })
}

describe('UploadForm', () => {
    beforeEach(() => {
        vi.mocked(submitImages).mockReset()
        vi.mocked(submitDemo).mockReset()
    })

    it('disables submission without selected files', () => {
        render(<UploadForm/>)

        expect(
            screen.getByRole('button', {name: 'Submit Job'}),
        ).toBeDisabled()
    })

    it('selects multiple images', async () => {
        const user = userEvent.setup()

        render(<UploadForm/>)

        await user.upload(
            screen.getByLabelText('Choose images'),
            [createImage('first.png'), createImage('second.png')],
        )

        expect(
            screen.getByText('2 image(s) selected'),
        ).toBeInTheDocument()
    })

    it('accepts dropped images', () => {
        render(<UploadForm/>)

        fireEvent.drop(
            screen.getByRole('button', {
                name: /drag & drop images/i,
            }),
            {
                dataTransfer: {
                    files: [createImage()],
                },
            },
        )

        expect(
            screen.getByText('1 image(s) selected'),
        ).toBeInTheDocument()
    })

    it('rejects unsupported file types', () => {
        render(<UploadForm/>)

        fireEvent.drop(
            screen.getByRole('button', {
                name: /drag & drop images/i,
            }),
            {
                dataTransfer: {
                    files: [
                        new File(['text'], 'document.txt', {
                            type: 'text/plain',
                        }),
                    ],
                },
            },
        )

        expect(screen.getByRole('alert')).toHaveTextContent(
            'Only PNG and JPEG images are supported.',
        )
    })

    it('rejects more than 64 images', () => {
        render(<UploadForm/>)

        const files = Array.from(
            {length: 65},
            (_, index) => createImage(`${index}.png`),
        )

        fireEvent.drop(
            screen.getByRole('button', {
                name: /drag & drop images/i,
            }),
            {
                dataTransfer: {files},
            },
        )

        expect(screen.getByRole('alert')).toHaveTextContent(
            'A job can contain up to 64 images.',
        )
    })

    it('submits images successfully', async () => {
        const user = userEvent.setup()
        const file = createImage()

        vi.mocked(submitImages).mockResolvedValue(submittedJob)

        render(<UploadForm/>)

        await user.upload(
            screen.getByLabelText('Choose images'),
            file,
        )

        await user.click(
            screen.getByRole('button', {name: 'Submit Job'}),
        )

        expect(submitImages).toHaveBeenCalledTimes(1)
        expect(submitImages).toHaveBeenCalledWith([file])

        expect(await screen.findByRole('status')).toHaveTextContent(
            'Job submitted successfully: test-job-123',
        )
    })

    it('handles upload failures', async () => {
        const user = userEvent.setup()

        vi.mocked(submitImages).mockRejectedValue(
            new Error('Server unavailable'),
        )

        render(<UploadForm/>)

        await user.upload(
            screen.getByLabelText('Choose images'),
            createImage(),
        )

        await user.click(
            screen.getByRole('button', {name: 'Submit Job'}),
        )

        expect(await screen.findByRole('alert')).toHaveTextContent(
            'Server unavailable',
        )
    })

    it('submits built-in samples only in demo mode', async () => {
        const user = userEvent.setup()
        vi.mocked(submitDemo).mockResolvedValue(submittedJob)
        render(<UploadForm demoMode/>)
        await user.click(screen.getByRole('button', {name: 'Try Sample Images'}))
        expect(submitDemo).toHaveBeenCalledTimes(1)
        expect(await screen.findByRole('status')).toHaveTextContent('Sample job submitted successfully')
    })

    it('enforces the demo image count limit', () => {
        render(<UploadForm demoMode/>)
        fireEvent.drop(screen.getByRole('button', {name: /drag & drop images/i}), {
            dataTransfer: {files: Array.from({length: 5}, (_, i) => createImage(`${i}.png`))},
        })
        expect(screen.getByRole('alert')).toHaveTextContent('up to 4 images')
    })

    it('enforces the demo byte limit', () => {
        render(<UploadForm demoMode/>)
        fireEvent.drop(screen.getByRole('button', {name: /drag & drop images/i}), {
            dataTransfer: {files: [new File([new Uint8Array(3 * 1024 * 1024 + 1)], 'large.png')]},
        })
        expect(screen.getByRole('alert')).toHaveTextContent('3 MiB per image')
    })

    it('does not show samples in local mode', () => {
        render(<UploadForm/>)
        expect(screen.queryByRole('button', {name: 'Try Sample Images'})).not.toBeInTheDocument()
    })

    it('clears selected images', async () => {
        const user = userEvent.setup()

        render(<UploadForm/>)

        await user.upload(
            screen.getByLabelText('Choose images'),
            createImage(),
        )

        await user.click(
            screen.getByRole('button', {name: 'Clear'}),
        )

        expect(
            screen.getByText('0 image(s) selected'),
        ).toBeInTheDocument()

        expect(
            screen.getByRole('button', {name: 'Submit Job'}),
        ).toBeDisabled()
    })
})