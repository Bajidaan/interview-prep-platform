/**
 * User types
 */

export interface User {
    id: string;
    email: string;
    full_name: string;
    is_active: boolean;
    avatar_url?: string;
    created_at: string;
}

export interface Token {
    access_token: string;
    refresh_token: string;
    token_type: string;
    expires_in: number;
}

/** Returned by register and login. */
export interface AuthResponse {
    user: User;
    tokens: Token;
}
