import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ThemeProvider } from '../../../contexts/ThemeContext'
import ChatWorkspace from './ChatWorkspace'
import * as chatService from '../../../services/chatService'

jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
    prefetch: jest.fn(),
  }),
}))

jest.mock('../../../services/chatService', () => {
  const actual = jest.requireActual('../../../services/chatService')
  return {
    ...actual,
    getCurrentUser: jest.fn(),
    fetchUserSessions: jest.fn(),
    logoutUser: jest.fn(),
  }
})

function renderWorkspace() {
  return render(
    <ThemeProvider>
      <ChatWorkspace />
    </ThemeProvider>
  )
}

beforeEach(() => {
  localStorage.clear()
  document.documentElement.classList.remove('dark')
  ;(chatService.getCurrentUser as jest.Mock).mockResolvedValue({
    id: 'user_123',
    email: 'patient@example.com',
    full_name: 'Jane Doe',
    role: 'user',
    is_active: true,
  })
  ;(chatService.fetchUserSessions as jest.Mock).mockResolvedValue([])
})

describe('ChatWorkspace', () => {
  it('renders healthcare platform title after auth hydration', async () => {
    renderWorkspace()
    await waitFor(() => {
      expect(screen.getByText('AI Healthcare Platform')).toBeInTheDocument()
    })
  })

  it('renders the welcome message', async () => {
    renderWorkspace()
    await waitFor(() => {
      expect(
        screen.getByText(/Share your symptoms for general guidance/i)
      ).toBeInTheDocument()
    })
  })

  it('renders the medical disclaimer banner', async () => {
    renderWorkspace()
    await waitFor(() => {
      expect(
        screen.getByText(/educational information only/i)
      ).toBeInTheDocument()
    })
  })

  it('renders the dark mode toggle button', async () => {
    renderWorkspace()
    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /switch to (dark|light) mode/i })
      ).toBeInTheDocument()
    })
  })

  it('dark mode toggle switches theme on click', async () => {
    renderWorkspace()
    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /switch to dark mode/i })
      ).toBeInTheDocument()
    })
    const toggleBtn = screen.getByRole('button', { name: /switch to dark mode/i })
    await userEvent.click(toggleBtn)
    expect(document.documentElement.classList.contains('dark')).toBe(true)
    expect(
      screen.getByRole('button', { name: /switch to light mode/i })
    ).toBeInTheDocument()
  })

  it('renders the mobile sidebar hamburger button', async () => {
    renderWorkspace()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Open sidebar' })).toBeInTheDocument()
    })
  })

  it('hamburger button opens the mobile sidebar overlay', async () => {
    const { container } = renderWorkspace()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Open sidebar' })).toBeInTheDocument()
    })
    expect(container.querySelector('[aria-hidden="true"]')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Open sidebar' }))
    expect(container.querySelector('[aria-hidden="true"]')).toBeInTheDocument()
  })
})
