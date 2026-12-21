/**
 * Sends requests to the backend, adding the access token and renewing it when it expires.
 */

import { useAuthStore } from '../store/authStore';
import type { Token } from '../types/user';

const BASE_URL = import.meta.env.VITE_API_URL ?? '';

export class ApiError extends Error {
    /** status is 0 when the server could not be reached */
    constructor(
        message: string,
        readonly status: number
    ) {
        super(message);
    }
}

interface ErrorBody {
    /** A sentence, or a list of field errors when FastAPI rejects the input */
    detail?: string | { msg: string }[];
    details?: { errors?: string[] };
}

function readableError(body: ErrorBody, status: number): string {
    if (body.details?.errors?.length) return body.details.errors.join('. ');
    if (typeof body.detail === 'string' && status !== 500) return body.detail;
    if (Array.isArray(body.detail)) {
        return body.detail.map((e) => e.msg.replace(/^Value error, /, '')).join('. ');
    }
    return `Something went wrong on our side (error ${status}). Please try again.`;
}

async function send(
    method: string,
    path: string,
    data: unknown,
    token: string | null
): Promise<Response> {
    try {
        return await fetch(`${BASE_URL}${path}`, {
            method,
            headers: {
                ...(data !== undefined && { 'Content-Type': 'application/json' }),
                ...(token && { Authorization: `Bearer ${token}` }),
            },
            body: data === undefined ? undefined : JSON.stringify(data),
        });
    } catch {
        throw new ApiError("Can't reach the server. Check your connection and try again.", 0);
    }
}

let renewal: Promise<string | null> | null = null;

async function requestNewToken(refreshToken: string | null): Promise<string | null> {
    const response = await send(
        'POST',
        '/api/v1/auth/refresh',
        { refresh_token: refreshToken },
        null
    );
    const auth = useAuthStore.getState();
    if (auth.refreshToken !== refreshToken) return null; // logged out or switched account
    if (response.ok) {
        const tokens: Token = await response.json();
        auth.setTokens(tokens);
        return tokens.access_token;
    }
    if (response.status >= 500) {
        throw new ApiError(readableError({}, response.status), response.status);
    }
    auth.expire();
    return null;
}

/** Get a new access token. Requests that fail together share one renewal. */
function renewToken(expired: string): Promise<string | null> {
    const { token, refreshToken } = useAuthStore.getState();
    if (token !== expired) return Promise.resolve(token); // already renewed, or logged out
    renewal ??= requestNewToken(refreshToken).finally(() => {
        renewal = null;
    });
    return renewal;
}

export async function request<T>(method: string, path: string, data?: unknown): Promise<T> {
    const token = useAuthStore.getState().token;
    let response = await send(method, path, data, token);
    if (response.status === 401 && token) {
        const renewed = await renewToken(token);
        if (!renewed) throw new ApiError('Your session has ended. Please log in again.', 401);
        response = await send(method, path, data, renewed);
    }
    if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new ApiError(readableError(body, response.status), response.status);
    }
    // 204 No Content has no body to parse
    return response.status === 204 ? (undefined as T) : response.json();
}
