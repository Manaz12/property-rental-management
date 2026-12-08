import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { StatusBadge } from '../components/StatusBadge';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { LoginPage } from '../pages/LoginPage';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';

describe('Frontend Components', () => {
  it('renders StatusBadge with correct label', () => {
    render(<StatusBadge value="OVERDUE" />);
    expect(screen.getByText('OVERDUE')).toBeInTheDocument();
  });

  it('renders ConfirmDialog and triggers callbacks', () => {
    let confirmed = false;
    render(
      <ConfirmDialog
        open={true}
        title="Delete Item"
        description="Are you sure?"
        onConfirm={() => {
          confirmed = true;
        }}
        onCancel={() => {}}
      />,
    );
    expect(screen.getByText('Delete Item')).toBeInTheDocument();
    fireEvent.click(screen.getByText('Confirm'));
    expect(confirmed).toBe(true);
  });

  it('renders LoginPage with demo quick-fill buttons', () => {
    render(
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>,
    );
    expect(screen.getByText('PropPulse')).toBeInTheDocument();
    fireEvent.click(screen.getByText('Admin Demo'));
    expect(screen.getByPlaceholderText('admin@demo.com')).toHaveValue('admin@demo.com');
  });
});
