import { useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, ArrowRight, Check } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { interviewKeys, interviewsApi } from '../api/interviews';
import { useAnswers } from '../hooks/useAnswers';
import type { SaveState } from '../hooks/useAnswers';
import { typeLabel } from '../lib/labels';
import type { InterviewDetail, InterviewQuestion } from '../types/interview';
import Message from './Message';
import ScoringWait from './ScoringWait';

const MAX_ANSWER = 10_000;

const SAVE_LABEL: Record<SaveState, string> = {
    saved: 'Saved',
    unsaved: 'Saving soon…',
    saving: 'Saving…',
    failed: 'Not saved',
};

const clock = (seconds: number) =>
    `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

const countWords = (text: string) => text.trim().split(/\s+/).filter(Boolean).length;

const listNumbers = (questions: InterviewQuestion[]) =>
    new Intl.ListFormat('en-GB').format(questions.map((q) => String(q.number)));

export default function InterviewRoom({ interview }: { interview: InterviewDetail }) {
    const { questions } = interview;
    const queryClient = useQueryClient();
    const { answers, change, save, addTime, state, error } = useAnswers(interview);

    const [index, setIndex] = useState(() =>
        Math.max(0, questions.findIndex((q) => !answers[q.id].trim()))
    );
    const question = questions[index];
    const [elapsed, setElapsed] = useState(question.duration_seconds);
    const [confirming, setConfirming] = useState(false);
    const heading = useRef<HTMLHeadingElement>(null);

    const finish = useMutation({
        mutationFn: async () => {
            await save();
            return interviewsApi.complete(interview.id);
        },
        onSuccess: (result) => {
            queryClient.setQueryData(interviewKeys.detail(interview.id), result);
            void queryClient.invalidateQueries({ queryKey: interviewKeys.list });
        },
        // It may have been scored after all, or be in progress in another tab
        onError: () =>
            queryClient.invalidateQueries({ queryKey: interviewKeys.detail(interview.id) }),
    });

    // Time spent on this question, while the page is actually visible
    useEffect(() => {
        if (finish.isPending) return;
        const timer = window.setInterval(() => {
            if (!document.hidden) setElapsed(addTime(question.id, 1));
        }, 1000);
        return () => window.clearInterval(timer);
    }, [question.id, addTime, finish.isPending]);

    const goTo = (next: number) => {
        void save().catch(() => undefined); // a failure is shown next to the answer
        setConfirming(false);
        setIndex(next);
        setElapsed(addTime(questions[next].id, 0));
        heading.current?.focus();
    };

    if (finish.isPending) return <ScoringWait />;

    const text = answers[question.id];
    const skipped = questions.filter((q) => !answers[q.id].trim());
    const isLast = index === questions.length - 1;
    const requestFinish = () => (skipped.length ? setConfirming(true) : finish.mutate());

    return (
        <div className="lg:grid lg:grid-cols-[13rem_1fr] lg:gap-14">
            <nav aria-label="Questions" className="mb-8 lg:mb-0">
                <p className="mb-3 hidden font-semibold lg:block">{interview.title}</p>
                <ol className="flex gap-2 lg:flex-col lg:gap-1">
                    {questions.map((q, i) => {
                        const answered = Boolean(answers[q.id].trim());
                        const current = i === index;
                        return (
                            <li key={q.id} className="flex-1">
                                <button
                                    type="button"
                                    onClick={() => goTo(i)}
                                    aria-current={current ? 'step' : undefined}
                                    className={`flex min-h-11 w-full items-center justify-center gap-2 rounded-lg px-3 transition-colors duration-150 lg:justify-between ${
                                        current
                                            ? 'bg-pine font-semibold text-white'
                                            : 'bg-paper-deep text-ink hover:bg-ink-line lg:bg-transparent lg:hover:bg-paper-deep'
                                    }`}
                                >
                                    <span>
                                        <span className="sr-only lg:not-sr-only">Question </span>
                                        {q.number}
                                    </span>
                                    {answered && (
                                        <>
                                            <Check aria-hidden strokeWidth={3} className="h-4 w-4" />
                                            <span className="sr-only">, answered</span>
                                        </>
                                    )}
                                </button>
                            </li>
                        );
                    })}
                </ol>
            </nav>

            <section aria-labelledby="question" className="min-w-0 max-w-3xl">
                <p className="flex flex-wrap justify-between gap-x-4 text-ink-soft">
                    <span>{typeLabel(question.category)}</span>
                    <span className="tabular-nums" aria-label="Time on this question">
                        {clock(elapsed)}
                    </span>
                </p>
                <h1
                    id="question"
                    ref={heading}
                    tabIndex={-1}
                    className="mt-2 text-xl leading-snug outline-none sm:text-2xl sm:leading-snug"
                >
                    {question.text}
                </h1>

                <label htmlFor="answer" className="mb-2 mt-7 block font-medium">
                    Your answer
                </label>
                <textarea
                    id="answer"
                    key={question.id}
                    className="field min-h-72 resize-y px-4 py-3 text-[1.0625rem] leading-relaxed"
                    maxLength={MAX_ANSWER}
                    value={text}
                    onChange={(e) => change(question.id, e.target.value)}
                    placeholder="Write it as you would say it to the interviewer."
                />
                <div className="mt-2 flex justify-between gap-4 text-sm text-ink-soft">
                    <span className="tabular-nums">
                        {countWords(text)} {countWords(text) === 1 ? 'word' : 'words'}
                        {text.length > MAX_ANSWER * 0.9 &&
                            `, ${(MAX_ANSWER - text.length).toLocaleString('en-GB')} characters left`}
                    </span>
                    <span className={state === 'failed' ? 'font-semibold text-danger' : ''}>
                        {(text || state !== 'saved') && SAVE_LABEL[state]}
                    </span>
                </div>

                <div className="mt-6 space-y-4">
                    {state === 'failed' && error && (
                        <Message>
                            {error.message} Your text is kept in this browser.{' '}
                            <button
                                type="button"
                                className="font-semibold underline underline-offset-4"
                                onClick={() => void save().catch(() => undefined)}
                            >
                                Save again
                            </button>
                        </Message>
                    )}
                    {finish.error && state !== 'failed' && (
                        <Message>{finish.error.message} Your answers are saved.</Message>
                    )}

                    {confirming && skipped.length > 0 ? (
                        <div
                            role="group"
                            aria-labelledby="skipped"
                            className="rounded-xl bg-paper-deep p-5"
                        >
                            <p id="skipped" className="font-semibold">
                                {skipped.length === questions.length
                                    ? 'You have not answered anything yet'
                                    : `No answer yet for ${skipped.length > 1 ? 'questions' : 'question'} ${listNumbers(skipped)}`}
                            </p>
                            <p className="mt-1 text-ink-soft">
                                {skipped.length === questions.length
                                    ? 'Answer at least one question to get feedback.'
                                    : 'Skipped questions count as 0 in your overall score. You can’t change answers after scoring.'}
                            </p>
                            <div className="mt-4 flex flex-wrap gap-3">
                                <button
                                    type="button"
                                    autoFocus
                                    className="btn-primary"
                                    onClick={() => goTo(questions.indexOf(skipped[0]))}
                                >
                                    Go to question {skipped[0].number}
                                </button>
                                {skipped.length < questions.length && (
                                    <button
                                        type="button"
                                        className="btn-quiet"
                                        onClick={() => finish.mutate()}
                                    >
                                        Finish anyway
                                    </button>
                                )}
                            </div>
                        </div>
                    ) : (
                        <div className="flex flex-wrap items-center gap-3">
                            {!isLast && (
                                <button
                                    type="button"
                                    className="btn-primary"
                                    onClick={() => goTo(index + 1)}
                                >
                                    Next question
                                    <ArrowRight aria-hidden className="h-5 w-5" />
                                </button>
                            )}
                            {(isLast || skipped.length === 0) && (
                                <button
                                    type="button"
                                    className={isLast ? 'btn-primary' : 'btn-quiet'}
                                    onClick={requestFinish}
                                >
                                    Finish and get feedback
                                </button>
                            )}
                            {index > 0 && (
                                <button
                                    type="button"
                                    className="btn-text"
                                    onClick={() => goTo(index - 1)}
                                >
                                    <ArrowLeft aria-hidden className="h-5 w-5" />
                                    Previous
                                </button>
                            )}
                        </div>
                    )}
                </div>
            </section>
        </div>
    );
}
