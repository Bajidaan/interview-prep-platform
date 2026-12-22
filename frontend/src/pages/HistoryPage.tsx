import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { interviewKeys, interviewsApi } from '../api/interviews';
import Message from '../components/Message';
import { usePageTitle } from '../hooks/usePageTitle';
import { formatDate, scoreWord, typeLabel } from '../lib/labels';
import { writeDrafts } from '../lib/drafts';
import type { Interview } from '../types/interview';

function Status({ interview }: { interview: Interview }) {
    if (interview.status === 'completed') {
        const score = interview.overall_score ?? 0;
        return (
            <>
                <span className="text-lg font-semibold tabular-nums">{score}</span>
                <span className="sr-only"> out of 100</span>
                <span className="block text-sm text-ink-soft">{scoreWord(score)}</span>
            </>
        );
    }
    if (interview.status === 'evaluating') return <span className="text-ink-soft">Scoring…</span>;
    return (
        <span className="font-semibold text-pine">
            {interview.status === 'scheduled' ? 'Start' : 'Continue'}
        </span>
    );
}

function Row({ interview }: { interview: Interview }) {
    const queryClient = useQueryClient();
    const [confirming, setConfirming] = useState(false);
    const removal = useMutation({
        mutationFn: () => interviewsApi.delete(interview.id),
        onSuccess: () => {
            writeDrafts(interview.id, {});
            queryClient.removeQueries({ queryKey: interviewKeys.detail(interview.id) });
            return queryClient.invalidateQueries({ queryKey: interviewKeys.list });
        },
    });

    if (confirming) {
        return (
            <li className="space-y-3 bg-paper-deep px-4 py-4 sm:px-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                    <p className="min-w-0 break-words">
                        Delete <strong className="font-semibold">{interview.title}</strong> with its
                        answers and feedback? This can’t be undone.
                    </p>
                    <div className="flex gap-3">
                        <button
                            type="button"
                            className="btn bg-danger text-white hover:bg-[#82190f]"
                            disabled={removal.isPending}
                            onClick={() => removal.mutate()}
                        >
                            {removal.isPending ? 'Deleting…' : 'Delete'}
                        </button>
                        <button
                            type="button"
                            autoFocus
                            className="btn-quiet"
                            onClick={() => setConfirming(false)}
                        >
                            Keep it
                        </button>
                    </div>
                </div>
                {removal.error && <Message>{removal.error.message}</Message>}
            </li>
        );
    }

    return (
        <li className="flex items-center transition-colors duration-150 hover:bg-paper-dim">
            <Link
                to={`/interviews/${interview.id}`}
                className="flex min-w-0 flex-1 items-center justify-between gap-5 py-4 pl-4 pr-2 focus-visible:-outline-offset-2 sm:pl-5"
            >
                <span className="min-w-0">
                    <span className="block break-words font-semibold">{interview.title}</span>
                    <span className="block text-sm text-ink-soft">
                        {typeLabel(interview.interview_type)}, {formatDate(interview.created_at)}
                    </span>
                </span>
                <span className="shrink-0 text-right">
                    <Status interview={interview} />
                </span>
            </Link>
            <button
                type="button"
                className="btn-text mx-1 w-11 shrink-0 hover:text-danger focus-visible:-outline-offset-2"
                aria-label={`Delete ${interview.title}`}
                onClick={() => setConfirming(true)}
            >
                <Trash2 aria-hidden className="h-5 w-5" />
            </button>
        </li>
    );
}

export default function HistoryPage() {
    usePageTitle('Your interviews');
    const { data: interviews, error, refetch } = useQuery({
        queryKey: interviewKeys.list,
        queryFn: interviewsApi.list,
        refetchOnMount: 'always',
        refetchInterval: (query) =>
            query.state.data?.some((i) => i.status === 'evaluating') ? 5000 : false,
    });

    if (interviews?.length === 0) {
        return (
            <div className="max-w-xl py-6 sm:py-12">
                <h1 className="text-3xl">Set up your first interview</h1>
                <p className="mt-3 text-lg text-ink-soft">
                    Find a job posting you like and paste it in. You get five questions written for
                    that job, and feedback on every answer. It works best with 20 quiet minutes.
                </p>
                <Link to="/interviews/new" className="btn-primary mt-7">
                    Start with a job posting
                </Link>
            </div>
        );
    }

    return (
        <>
            <h1 className="text-3xl">Your interviews</h1>
            <div className="mt-7">
                {interviews ? (
                    <ul className="divide-y divide-ink-line overflow-hidden rounded-xl border border-ink-line bg-paper">
                        {interviews.map((interview) => (
                            <Row key={interview.id} interview={interview} />
                        ))}
                    </ul>
                ) : error ? (
                    <div className="max-w-xl space-y-5">
                        <Message>{error.message}</Message>
                        <button type="button" className="btn-primary" onClick={() => void refetch()}>
                            Try again
                        </button>
                    </div>
                ) : (
                    <div role="status" className="animate-pulse space-y-px overflow-hidden rounded-xl">
                        <span className="sr-only">Loading your interviews</span>
                        {[0, 1, 2].map((i) => (
                            <div key={i} className="h-[4.75rem] bg-paper-deep" />
                        ))}
                    </div>
                )}
            </div>
        </>
    );
}
