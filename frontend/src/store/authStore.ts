/**
 * Who is logged in. Kept in localStorage so it survives a reload.
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { clearDrafts } from '../lib/drafts';
import type { AuthResponse, Token, User } from '../types/user';

interface AuthState {
    user: User | null;
    token: string | null;
    refreshToken: string | null;

    logIn: (auth: AuthResponse) => void;
    setTokens: (tokens: Token) => void;
    /** The session ran out: unsaved answers stay in this browser for the next login */
    expire: () => void;
    logOut: () => void;
}

const LOGGED_OUT = { user: null, token: null, refreshToken: null };
const STORAGE_KEY = 'auth';

export const useAuthStore = create<AuthState>()(
    persist(
        (set) => ({
            ...LOGGED_OUT,
            logIn: ({ user, tokens }) =>
                set({ user, token: tokens.access_token, refreshToken: tokens.refresh_token }),
            setTokens: (tokens) =>
                set({ token: tokens.access_token, refreshToken: tokens.refresh_token }),
            expire: () => set(LOGGED_OUT),
            logOut: () => {
                clearDrafts();
                set(LOGGED_OUT);
            },
        }),
        { name: STORAGE_KEY }
    )
);

// Follow logins, logouts and renewed tokens from other tabs
window.addEventListener('storage', (event) => {
    if (event.key === STORAGE_KEY) void useAuthStore.persist.rehydrate();
});
