import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { readDrafts, writeDrafts } from '../lib/drafts';
import { useAuthStore } from '../store/authStore';
import { logIn, mockServer, reply, tokens } from '../test-utils';
import { request } from './client';

beforeEach(logIn);
afterEach(() => {
    localStorage.clear();
    vi.unstubAllGlobals();
});

test('an expired token is renewed once for all waiting requests', async () => {
    const server = mockServer((_, path, __, token) => {
        if (path.endsWith('/refresh')) return reply(200, tokens('new'));
        return token === 'Bearer new' ? reply(200, { path }) : reply(401, {});
    });
    const results = await Promise.all(['/a', '/b', '/c'].map((p) => request('GET', p)));
    expect(results).toEqual([{ path: '/a' }, { path: '/b' }, { path: '/c' }]);
    expect(server.mock.calls.filter(([url]) => url.endsWith('/refresh'))).toHaveLength(1);
    expect(useAuthStore.getState().refreshToken).toBe('new-refresh');
});

test('a rejected renewal ends the session but keeps unsaved answers', async () => {
    writeDrafts('i1', { q1: 'text' });
    mockServer(() => reply(401, {}));
    await expect(request('GET', '/a')).rejects.toThrow('session has ended');
    expect(useAuthStore.getState().user).toBeNull();
    expect(readDrafts('i1')).toEqual({ q1: 'text' });
});

test('a server fault or lost connection during renewal does not log anyone out', async () => {
    mockServer((_, path) => reply(path.endsWith('/refresh') ? 503 : 401, {}));
    await expect(request('GET', '/a')).rejects.toMatchObject({ status: 503 });
    mockServer((_, path) => {
        if (path.endsWith('/refresh')) throw new TypeError('offline');
        return reply(401, {});
    });
    await expect(request('GET', '/a')).rejects.toMatchObject({ status: 0 });
    expect(useAuthStore.getState().user).not.toBeNull();
});

test('logging out during a renewal stays logged out', async () => {
    mockServer((_, path) => {
        if (!path.endsWith('/refresh')) return reply(401, {});
        useAuthStore.getState().logOut();
        return reply(200, tokens('new'));
    });
    await expect(request('GET', '/a')).rejects.toThrow('session has ended');
    expect(useAuthStore.getState().token).toBeNull();
});

test('a wrong password shows the message from the server', async () => {
    useAuthStore.getState().logOut();
    const server = mockServer(() => reply(401, { detail: 'Invalid email or password' }));
    await expect(request('POST', '/login', {})).rejects.toThrow('Invalid email or password');
    expect(server).toHaveBeenCalledTimes(1);
});

test('validation errors are readable', async () => {
    mockServer(() => reply(422, { detail: [{ msg: 'Value error, Passwords do not match' }] }));
    await expect(request('POST', '/a', {})).rejects.toThrow(/^Passwords do not match$/);
    mockServer(() => reply(422, { detail: 'Weak', details: { errors: ['Too short', 'No digit'] } }));
    await expect(request('POST', '/a', {})).rejects.toThrow('Too short. No digit');
});
