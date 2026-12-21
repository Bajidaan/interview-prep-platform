import { cleanup, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { readDrafts, writeDrafts } from '../lib/drafts';
import { interview, logIn, mockServer, renderPage, reply } from '../test-utils';
import InterviewRoom from './InterviewRoom';

let saved: [string, string][];

const accept = (_: string, path: string, body: { answer: string }) => {
    if (path.endsWith('/answer')) saved.push([path.split('/').at(-2)!, body.answer]);
    return reply(200, interview);
};

beforeEach(() => {
    saved = [];
    logIn();
});
afterEach(() => {
    cleanup();
    localStorage.clear();
    vi.unstubAllGlobals();
});

const box = () => screen.getByLabelText<HTMLTextAreaElement>('Your answer');

test('typing is saved after a pause, once', async () => {
    mockServer(accept);
    renderPage(<InterviewRoom interview={interview} />);
    await userEvent.type(box(), 'Hello there');
    expect(saved).toEqual([]);
    await waitFor(() => expect(saved).toEqual([['q1', 'Hello there']]), { timeout: 3000 });
    await screen.findByText('Saved');
    expect(readDrafts('i1')).toEqual({});
});

test('moving on saves at once, and each question keeps its own text', async () => {
    mockServer(accept);
    renderPage(<InterviewRoom interview={interview} />);
    await userEvent.type(box(), 'First');
    await userEvent.click(screen.getByRole('button', { name: 'Next question' }));
    expect(box().value).toBe('');
    await waitFor(() => expect(saved).toEqual([['q1', 'First']]));
    await userEvent.click(screen.getByRole('button', { name: 'Previous' }));
    expect(box().value).toBe('First');
});

test('text typed while a save is running is not lost', async () => {
    let release = () => {};
    let calls = 0;
    mockServer(async (method, path, body) => {
        if (calls++ === 0) await new Promise<void>((resolve) => (release = resolve));
        return accept(method, path, body);
    });
    renderPage(<InterviewRoom interview={interview} />);
    await userEvent.type(box(), 'A');
    await screen.findByText('Saving…', undefined, { timeout: 3000 });
    await userEvent.type(box(), 'B');
    release();
    await waitFor(() => expect(saved).toEqual([['q1', 'A'], ['q1', 'AB']]), { timeout: 3000 });
});

test('a failed save keeps the text in the browser and can be repeated', async () => {
    mockServer(() => {
        throw new TypeError('offline');
    });
    renderPage(<InterviewRoom interview={interview} />);
    await userEvent.type(box(), 'Precious');
    await screen.findByRole('alert', undefined, { timeout: 3000 });
    expect(readDrafts('i1')).toEqual({ q1: 'Precious' });
    cleanup();

    // Back later, with a connection
    mockServer(accept);
    renderPage(<InterviewRoom interview={interview} />);
    expect(screen.getByText('Question text 2')).toBeTruthy(); // the first unanswered one
    await waitFor(() => expect(saved).toContainEqual(['q1', 'Precious']));
});

test('leaving the page saves what was just typed', async () => {
    mockServer(accept);
    const page = renderPage(<InterviewRoom interview={interview} />);
    await userEvent.type(box(), 'Quick');
    page.unmount();
    await waitFor(() => expect(saved).toEqual([['q1', 'Quick']]));
});

test('finishing with a skipped question asks first', async () => {
    const server = mockServer(accept);
    writeDrafts('i1', { q1: 'Done' });
    renderPage(<InterviewRoom interview={interview} />);
    await userEvent.click(screen.getByRole('button', { name: 'Finish and get feedback' }));
    const completed = () => server.mock.calls.some(([url]) => url.endsWith('/complete'));
    expect(screen.getByText('No answer yet for question 2')).toBeTruthy();
    expect(completed()).toBe(false);
    await userEvent.click(screen.getByRole('button', { name: 'Finish anyway' }));
    await waitFor(() => expect(completed()).toBe(true));
    expect(saved).toEqual([['q1', 'Done']]);
});

test('finishing does not score answers that could not be saved', async () => {
    const server = mockServer(() => reply(503, { detail: 'Down' }));
    writeDrafts('i1', { q1: 'One', q2: 'Two' });
    renderPage(<InterviewRoom interview={interview} />);
    await userEvent.click(screen.getByRole('button', { name: 'Finish and get feedback' }));
    await screen.findByRole('alert');
    expect(server.mock.calls.some(([url]) => url.endsWith('/complete'))).toBe(false);
});
