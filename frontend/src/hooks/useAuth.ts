/**
 * Authentication hook
 */

import { useMutation, useQuery } from '@tanstack/react-query';
import { useAuthStore } from '../store/authStore';
import { authApi } from '../api/auth';

export function useAuth() {
    const { user, token, isAuthenticated, setAuth, logout } = useAuthStore();

    const loginMutation = useMutation({
        mutationFn: authApi.login,
        onSuccess: async (tokens) => {
            const user = await authApi.getCurrentUser(tokens.access_token);
            setAuth(user, tokens);
        },
    });

    const registerMutation = useMutation({
        mutationFn: authApi.register,
        onSuccess: async (tokens) => {
            const user = await authApi.getCurrentUser(tokens.access_token);
            setAuth(user, tokens);
        },
    });

    const { data: currentUser, refetch: refetchUser } = useQuery({
        queryKey: ['currentUser'],
        queryFn: () => (token ? authApi.getCurrentUser(token) : null),
        enabled: !!token,
    });

    return {
        user: currentUser || user,
        token,
        isAuthenticated,
        login: loginMutation.mutate,
        register: registerMutation.mutate,
        logout,
        isLoading: loginMutation.isPending || registerMutation.isPending,
        error: loginMutation.error || registerMutation.error,
        refetchUser,
    };
}
