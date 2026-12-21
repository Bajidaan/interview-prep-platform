import type { AuthResponse } from '../types/user';
import { request } from './client';

export const authApi = {
    login: (email: string, password: string) =>
        request<AuthResponse>('POST', '/api/v1/auth/login', { email, password }),

    register: (email: string, password: string, fullName: string) =>
        request<AuthResponse>('POST', '/api/v1/auth/register', {
            email,
            password,
            password_confirm: password,
            full_name: fullName.trim() || undefined,
        }),
};
