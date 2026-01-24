import { Link } from 'react-router-dom';
import { useAuthStore } from '../../store/authStore';

export default function Header() {
    const { isAuthenticated, user, logout } = useAuthStore();

    return (
        <header className="bg-white dark:bg-secondary-800 shadow-sm border-b border-gray-200 dark:border-secondary-700">
            <div className="container mx-auto px-4">
                <div className="flex items-center justify-between h-16">
                    {/* Logo */}
                    <Link to="/" className="flex items-center space-x-2">
                        <span className="text-2xl font-bold text-primary-600">Interview Prep</span>
                    </Link>

                    {/* Navigation */}
                    <nav className="hidden md:flex items-center space-x-8">
                        <Link
                            to="/dashboard"
                            className="text-secondary-600 hover:text-primary-600 transition-colors"
                        >
                            Dashboard
                        </Link>
                        <Link
                            to="/interview"
                            className="text-secondary-600 hover:text-primary-600 transition-colors"
                        >
                            Practice
                        </Link>
                    </nav>

                    {/* Auth buttons */}
                    <div className="flex items-center space-x-4">
                        {isAuthenticated ? (
                            <>
                                <span className="text-secondary-600">{user?.full_name}</span>
                                <button
                                    onClick={() => logout()}
                                    className="px-4 py-2 text-sm font-medium text-secondary-600 hover:text-primary-600 transition-colors"
                                >
                                    Logout
                                </button>
                            </>
                        ) : (
                            <>
                                <Link
                                    to="/login"
                                    className="px-4 py-2 text-sm font-medium text-secondary-600 hover:text-primary-600 transition-colors"
                                >
                                    Sign In
                                </Link>
                                <Link
                                    to="/register"
                                    className="px-4 py-2 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 rounded-lg transition-colors"
                                >
                                    Get Started
                                </Link>
                            </>
                        )}
                    </div>
                </div>
            </div>
        </header>
    );
}
