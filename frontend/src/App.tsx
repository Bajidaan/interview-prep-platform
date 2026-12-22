import { Link, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { usePageTitle } from './hooks/usePageTitle';
import AuthPage from './pages/AuthPage';
import HistoryPage from './pages/HistoryPage';
import InterviewPage from './pages/InterviewPage';
import NewInterviewPage from './pages/NewInterviewPage';

function NotFound() {
    usePageTitle('Page not found');
    return (
        <div>
            <h1 className="text-3xl">There is no page here</h1>
            <p className="mt-2 text-ink-soft">The address may be mistyped or out of date.</p>
            <Link to="/" className="btn-primary mt-6">
                Go to your interviews
            </Link>
        </div>
    );
}

export default function App() {
    return (
        <Routes>
            <Route path="/login" element={<AuthPage key="login" mode="login" />} />
            <Route path="/register" element={<AuthPage key="register" mode="register" />} />
            <Route element={<Layout />}>
                <Route path="/" element={<HistoryPage />} />
                <Route path="/interviews/new" element={<NewInterviewPage />} />
                <Route path="/interviews/:id" element={<InterviewPage />} />
                <Route path="*" element={<NotFound />} />
            </Route>
        </Routes>
    );
}
