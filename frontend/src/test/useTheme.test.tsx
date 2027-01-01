import {
    beforeEach,
    afterEach,
    describe,
    expect,
    it,
} from 'vitest'

import {act, renderHook} from '@testing-library/react'
import {useTheme} from '../hooks/useTheme'

describe('useTheme', () => {
    beforeEach(() => {
        localStorage.removeItem('taskflow-theme')
        delete document.documentElement.dataset.theme
    })

    afterEach(() => {
        localStorage.removeItem('taskflow-theme')
        delete document.documentElement.dataset.theme
    })

    it('uses dark mode by default', () => {
        const {result} = renderHook(() => useTheme())

        expect(result.current.theme).toBe('dark')

        expect(document.documentElement).toHaveAttribute(
            'data-theme',
            'dark',
        )
    })

    it('switches themes and persists the selection', () => {
        const {result} = renderHook(() => useTheme())

        act(() => {
            result.current.toggleTheme()
        })

        expect(result.current.theme).toBe('light')
        expect(localStorage.getItem('taskflow-theme')).toBe('light')

        act(() => {
            result.current.toggleTheme()
        })

        expect(result.current.theme).toBe('dark')
        expect(localStorage.getItem('taskflow-theme')).toBe('dark')
    })

    it('restores the saved theme', () => {
        localStorage.setItem('taskflow-theme', 'light')

        const {result} = renderHook(() => useTheme())

        expect(result.current.theme).toBe('light')
    })
})