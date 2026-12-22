import { useQueryClient } from '@tanstack/react-query';
import { LogOut, Plus } from 'lucide-react';
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import Brand from './Brand';

/** The frame around every page that needs a login. */
export default function Layout() {
    const { user, logOut } = useAuthStore();
    const queryClient = useQueryClient();
    const navigate = useNavigate();
    const { pathname } = useLocation();

    if (!user) return <Navigate to="/login" replace state={{ from: pathname }} />;

    const leave = () => {
        logOut();
        queryClient.clear();
        navigate('/login', { replace: true });
    };

    return (
        <>
            <header className="border-b border-ink-line bg-paper">
                <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-3 px-4 sm:px-6">
                    <Link to="/" className="rounded">
                        <Brand />
                    </Link>
                    <div className="flex items-center gap-1 sm:gap-3">
                        {pathname !== '/interviews/new' && (
                            <Link to="/interviews/new" className="btn-text min-w-11">
                                <Plus aria-hidden className="h-5 w-5" />
                                <span className="sr-only sm:not-sr-only">New interview</span>
                            </Link>
                        )}
                        <span className="hidden max-w-48 truncate text-ink-soft md:block">
                            {user.full_name}
                        </span>
                        <button type="button" onClick={leave} className="btn-text min-w-11">
                            <LogOut aria-hidden className="h-5 w-5" />
                            <span className="sr-only sm:not-sr-only">Log out</span>
                        </button>
                    </div>
                </div>
            </header>
            <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 sm:py-12">
                <Outlet />
            </main>
        </>
    );
}
