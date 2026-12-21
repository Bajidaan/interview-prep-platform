/**
 * Authentication API functions
 */

import { apiClient } from './client';
import type { AuthResponse, User, Token } from '../types/user';

interface LoginRequest {
    email: string;
    password: string;
}

interface RegisterRequest {
    email: string;
    password: string;
    password_confirm: string;
    full_name?: string;
}

export const authApi = {
    login: (data: LoginRequest): Promise<AuthResponse> =>
        apiClient.post('/api/v1/auth/login', data),

    register: (data: RegisterRequest): Promise<AuthResponse> =>
        apiClient.post('/api/v1/auth/register', data),

    refresh: (refreshToken: string): Promise<Token> =>
        apiClient.post('/api/v1/auth/refresh', { refresh_token: refreshToken }),

    getCurrentUser: (token: string): Promise<User> =>
        apiClient.get('/api/v1/users/me', { token }),
};
