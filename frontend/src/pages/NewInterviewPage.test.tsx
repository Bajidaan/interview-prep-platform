import { cleanup, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { logIn, mockServer, renderPage, reply } from '../test-utils';
import NewInterviewPage from './NewInterviewPage';

const REASON = 'You can set up 5 interviews in 24 hours. You can try again in about 4 hours.';

beforeEach(logIn);
afterEach(() => {
    cleanup();
    localStorage.clear();
    vi.unstubAllGlobals();
});

const button = () => screen.getByRole<HTMLButtonElement>('button', { name: 'Write my questions' });

test('says when no interviews are left, before the form is filled in', async () => {
    mockServer(() => reply(200, { remaining: 0, reason: REASON }));
    renderPage(<NewInterviewPage />);
    await screen.findByText(REASON);
    expect(button().disabled).toBe(true);
});

test('reaching the limit while creating keeps what was typed', async () => {
    let remaining = 1;
    mockServer((method) => {
        if (method === 'GET') return reply(200, { remaining, reason: remaining ? null : REASON });
        remaining = 0; // used up in another tab
        return reply(429, { detail: REASON, details: { retry_after: 60 } });
    });
    renderPage(<NewInterviewPage />);
    await screen.findByText('This is your last interview for now.');
    await userEvent.type(screen.getByLabelText('Job title'), 'Developer');
    await userEvent.click(button());
    expect(await screen.findAllByText(REASON)).toHaveLength(1);
    expect(screen.getByLabelText<HTMLInputElement>('Job title').value).toBe('Developer');
});

test('the form still works when the limit cannot be read', async () => {
    mockServer(() => reply(500));
    renderPage(<NewInterviewPage />);
    expect(button().disabled).toBe(false);
});
