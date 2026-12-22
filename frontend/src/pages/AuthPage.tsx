import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Check } from 'lucide-react';
import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { authApi } from '../api/auth';
import Brand from '../components/Brand';
import Message from '../components/Message';
import { usePageTitle } from '../hooks/usePageTitle';
import { useAuthStore } from '../store/authStore';

/** The same rules as validate_password_strength in the backend. */
const PASSWORD_RULES: [string, (password: string) => boolean][] = [
    ['8 characters or more', (p) => [...p].length >= 8],
    ['A capital and a small letter', (p) => /\p{Lu}/u.test(p) && /\p{Ll}/u.test(p)],
    ['A number', (p) => /\d/.test(p)],
    ['A symbol, such as ! or ?', (p) => /[!@#$%^&*()_+\-=[\]{}|;:,.<>?]/.test(p)],
];

function PasswordRules({ password }: { password: string }) {
    return (
        <ul id="password-rules" className="mt-3 space-y-1 text-sm">
            {PASSWORD_RULES.map(([label, passes]) => {
                const met = passes(password);
                return (
                    <li
                        key={label}
                        className={`flex items-center gap-2 ${met ? 'text-pine' : 'text-ink-soft'}`}
                    >
                        <Check
                            aria-hidden
                            strokeWidth={3}
                            className={`h-4 w-4 ${met ? '' : 'opacity-25'}`}
                        />
                        {label}
                        {met && <span className="sr-only">(done)</span>}
                    </li>
                );
            })}
        </ul>
    );
}

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
    const isNew = mode === 'register';
    usePageTitle(isNew ? 'Create an account' : 'Log in');
    const { user, logIn } = useAuthStore();
    const queryClient = useQueryClient();
    const location = useLocation();

    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);

    const submission = useMutation({
        mutationFn: () =>
            isNew ? authApi.register(email, password, name) : authApi.login(email, password),
        onSuccess: (auth) => {
            queryClient.clear(); // nothing from a previous account may show up
            logIn(auth);
        },
    });

    if (user) return <Navigate to={location.state?.from ?? '/'} replace />;

    const submit = (event: FormEvent) => {
        event.preventDefault();
        submission.mutate();
    };
    const action = isNew ? 'Create account' : 'Log in';
    const pending = isNew ? 'Creating account…' : 'Logging in…';

    return (
        <div className="grid min-h-screen grid-rows-[auto_1fr] bg-paper lg:grid-cols-[5fr_6fr] lg:grid-rows-1">
            <div className="flex flex-col bg-pine px-6 py-8 text-white sm:px-10 lg:p-14">
                <Brand />
                <div className="mt-6 max-w-md lg:my-auto">
                    <p className="text-balance text-2xl font-semibold leading-tight tracking-[-0.02em] sm:text-3xl lg:text-4xl lg:leading-tight">
                        Practise for the job you actually want.
                    </p>
                    <p className="mt-3 text-[#cfe5dc] lg:mt-4 lg:text-lg">
                        Paste a job description and get five questions written for it. Type your
                        answers, then see how each one scored and how to make it stronger.
                    </p>
                </div>
            </div>

            <main className="flex items-start justify-center px-6 py-10 sm:px-10 lg:items-center">
                <form onSubmit={submit} className="w-full max-w-sm">
                    <h1 className="text-2xl">{isNew ? 'Create your account' : 'Log in'}</h1>
                    <p className="mt-1 text-ink-soft">
                        {isNew ? 'Already have one? ' : 'New here? '}
                        <Link
                            to={isNew ? '/login' : '/register'}
                            state={location.state}
                            className="link"
                        >
                            {isNew ? 'Log in' : 'Create an account'}
                        </Link>
                    </p>

                    <div className="mt-8 space-y-5">
                        {isNew && (
                            <div>
                                <label htmlFor="name" className="mb-1.5 block font-medium">
                                    Name{' '}
                                    <span className="font-normal text-ink-soft">(optional)</span>
                                </label>
                                <input
                                    id="name"
                                    className="field"
                                    autoComplete="name"
                                    maxLength={255}
                                    value={name}
                                    onChange={(e) => setName(e.target.value)}
                                />
                            </div>
                        )}
                        <div>
                            <label htmlFor="email" className="mb-1.5 block font-medium">
                                Email
                            </label>
                            <input
                                id="email"
                                type="email"
                                required
                                className="field"
                                autoComplete="email"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                            />
                        </div>
                        <div>
                            <div className="mb-1.5 flex items-baseline justify-between">
                                <label htmlFor="password" className="font-medium">
                                    Password
                                </label>
                                <button
                                    type="button"
                                    className="link text-sm"
                                    onClick={() => setShowPassword(!showPassword)}
                                >
                                    {showPassword ? 'Hide password' : 'Show password'}
                                </button>
                            </div>
                            <input
                                id="password"
                                type={showPassword ? 'text' : 'password'}
                                required
                                className="field"
                                autoComplete={isNew ? 'new-password' : 'current-password'}
                                aria-describedby={isNew ? 'password-rules' : undefined}
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                            />
                            {isNew && <PasswordRules password={password} />}
                        </div>
                    </div>

                    {submission.error && (
                        <div className="mt-6">
                            <Message>{submission.error.message}</Message>
                        </div>
                    )}
                    <button
                        type="submit"
                        className="btn-primary mt-6 w-full"
                        disabled={submission.isPending}
                    >
                        {submission.isPending ? pending : action}
                    </button>
                </form>
            </main>
        </div>
    );
}
