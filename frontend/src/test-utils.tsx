import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import type { ReactNode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { useAuthStore } from './store/authStore';
import type { InterviewDetail } from './types/interview';
import type { User } from './types/user';

export const reply = (status: number, body?: unknown) =>
    new Response(body === undefined ? null : JSON.stringify(body), { status });

/** Replace the network with a function. */
export function mockServer(
    handle: (method: string, path: string, body: never, token: string | null) => Response | Promise<Response>
) {
    const fetchMock = vi.fn(async (url: string, init: RequestInit) =>
        handle(
            init.method ?? 'GET',
            url,
            (init.body ? JSON.parse(init.body as string) : undefined) as never,
            new Headers(init.headers).get('Authorization')
        )
    );
    vi.stubGlobal('fetch', fetchMock);
    return fetchMock;
}

export const user: User = {
    id: 'u1', email: 'ada@example.com', full_name: 'Ada', is_active: true, created_at: '',
};

export const tokens = (name: string) => ({
    access_token: name, refresh_token: `${name}-refresh`, token_type: 'bearer', expires_in: 1800,
});

export const logIn = () => useAuthStore.getState().logIn({ user, tokens: tokens('old') });

export const interview: InterviewDetail = {
    id: 'i1', title: 'Developer at Acme', interview_type: 'mixed', status: 'in_progress',
    target_role: 'Developer', target_company: 'Acme', job_description: null, difficulty_level: 6,
    total_duration_seconds: 0, overall_score: null, notes: null, started_at: null,
    completed_at: null, created_at: '2026-01-01T00:00:00Z',
    questions: [1, 2].map((number) => ({
        id: `q${number}`, number, text: `Question text ${number}`, category: 'technical',
        answer: null, duration_seconds: 0, key_points: null, feedback: null,
    })),
};

export function renderPage(page: ReactNode, path = '/') {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    return render(
        <QueryClientProvider client={client}>
            <MemoryRouter initialEntries={[path]}>{page}</MemoryRouter>
        </QueryClientProvider>
    );
}
