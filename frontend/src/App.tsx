import { Routes, Route } from 'react-router-dom';
import { useAuthStore } from './store/authStore';
import Header from './components/layout/Header';

// Placeholder pages - will be implemented in features/
const HomePage = () => (
    <div className="text-center py-20">
        <h1 className="text-4xl font-bold text-primary-600 mb-4">
            Welcome to Interview Prep Platform
        </h1>
        <p className="text-secondary-600 text-lg">
            Practice interviews with AI-powered feedback
        </p>
    </div>
);

const DashboardPage = () => (
    <div className="p-8">
        <h1 className="text-2xl font-bold mb-4">Dashboard</h1>
        <p>Your interview practice dashboard</p>
    </div>
);

const InterviewPage = () => (
    <div className="p-8">
        <h1 className="text-2xl font-bold mb-4">Interview Room</h1>
        <p>Start your practice interview</p>
    </div>
);

function App() {
    const { isAuthenticated } = useAuthStore();

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-secondary-900">
            <Header />
            <main className="container mx-auto px-4 py-8">
                <Routes>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/dashboard" element={<DashboardPage />} />
                    <Route path="/interview/:id?" element={<InterviewPage />} />
                </Routes>
            </main>
        </div>
    );
}

export default App;
