import {beforeEach, describe, expect, it, vi} from 'vitest'
import {fireEvent, render, screen} from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import UploadForm from '../components/UploadForm'
import {submitImages} from '../api'
import type {Job} from '../types'

vi.mock('../api', () => ({
    submitImages: vi.fn(),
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