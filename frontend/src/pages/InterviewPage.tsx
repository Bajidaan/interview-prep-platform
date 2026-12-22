import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';
import { ApiError } from '../api/client';
import { interviewKeys, interviewsApi } from '../api/interviews';
import InterviewRoom from '../components/InterviewRoom';
import Message from '../components/Message';
import Results from '../components/Results';
import ScoringWait from '../components/ScoringWait';
import { usePageTitle } from '../hooks/usePageTitle';

/** One interview: the room while it is open, the results once it is scored. */
export default function InterviewPage() {
    const { id = '' } = useParams();
    const queryClient = useQueryClient();
    const { data: interview, error, refetch } = useQuery({
        queryKey: interviewKeys.detail(id),
        queryFn: () => interviewsApi.get(id),
        refetchInterval: (query) => (query.state.data?.status === 'evaluating' ? 3000 : false),
    });
    usePageTitle(interview?.title ?? 'Interview');

    // For when the server stopped halfway through scoring
    const rescore = useMutation({
        mutationFn: () => interviewsApi.complete(id),
        onSuccess: (result) => queryClient.setQueryData(interviewKeys.detail(id), result),
    });

    if (!interview) {
        if (!error) {
            return (
                <div role="status" className="max-w-3xl animate-pulse space-y-4">
                    <span className="sr-only">Loading the interview</span>
                    <div className="h-8 w-2/3 rounded-lg bg-paper-deep" />
                    <div className="h-72 rounded-lg bg-paper-deep" />
                </div>
            );
        }
        const missing = error instanceof ApiError && [404, 422].includes(error.status);
        return (
            <div className="max-w-xl space-y-5">
                <Message>
                    {missing ? 'This interview does not exist, or it was deleted.' : error.message}
                </Message>
                <div className="flex flex-wrap gap-3">
                    {!missing && (
                        <button type="button" className="btn-primary" onClick={() => void refetch()}>
                            Try again
                        </button>
                    )}
                    <Link to="/" className="btn-quiet">
                        Back to your interviews
                    </Link>
                </div>
            </div>
        );
    }

    if (interview.status === 'completed') return <Results interview={interview} />;
    if (interview.status === 'evaluating') {
        return (
            <>
                <ScoringWait />
                <div className="mx-auto max-w-lg space-y-4 text-sm text-ink-soft">
                    <p>
                        Still here after ten minutes?{' '}
                        <button
                            type="button"
                            className="link"
                            disabled={rescore.isPending}
                            onClick={() => rescore.mutate()}
                        >
                            Start scoring again
                        </button>
                    </p>
                    {rescore.error && <Message kind="notice">{rescore.error.message}</Message>}
                </div>
            </>
        );
    }
    return <InterviewRoom key={interview.id} interview={interview} />;
}
