import { RotateCcw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { formatDate, formatMinutes, sameJob, scoreWord, typeLabel } from '../lib/labels';
import type { Feedback, InterviewDetail, InterviewQuestion } from '../types/interview';
import Message from './Message';

type Scored = InterviewQuestion & { feedback: Feedback };

const isScored = (question: InterviewQuestion): question is Scored => question.feedback !== null;

function ScoreTable({ questions }: { questions: InterviewQuestion[] }) {
    const part = 'hidden py-3 pr-4 text-right sm:table-cell';
    return (
        <table className="w-full tabular-nums">
            <caption className="sr-only">Scores by question, out of 100</caption>
            <thead className="border-b border-ink-edge text-sm text-ink-soft">
                <tr>
                    <th scope="col" className="py-2 pr-4 text-left font-medium">Question</th>
                    <th scope="col" className={`${part} py-2 font-medium`}>Content</th>
                    <th scope="col" className={`${part} py-2 font-medium`}>Clarity</th>
                    <th scope="col" className={`${part} py-2 font-medium`}>Structure</th>
                    <th scope="col" className="py-2 text-right font-medium">Score</th>
                </tr>
            </thead>
            <tbody className="divide-y divide-ink-line">
                {questions.map((q) => (
                    <tr key={q.id}>
                        <th scope="row" className="max-w-0 py-1 pr-4 text-left font-normal sm:w-1/2">
                            <a
                                href={`#question-${q.number}`}
                                className="flex min-h-11 items-center gap-2 rounded hover:text-pine hover:underline"
                            >
                                <span className="text-ink-soft">{q.number}</span>
                                <span className="truncate">{q.text}</span>
                            </a>
                        </th>
                        <td className={part}>{q.feedback?.content_score ?? '–'}</td>
                        <td className={part}>{q.feedback?.communication_score ?? '–'}</td>
                        <td className={part}>{q.feedback?.structure_score ?? '–'}</td>
                        <td className="whitespace-nowrap py-3 text-right font-semibold">
                            {q.feedback ? q.feedback.overall_score : 'Skipped'}
                        </td>
                    </tr>
                ))}
            </tbody>
        </table>
    );
}

function Points({ title, items }: { title: string; items: string[] }) {
    if (items.length === 0) return null;
    return (
        <div>
            <h3>{title}</h3>
            <ul className="mt-2 list-disc space-y-1.5 pl-5 marker:text-ink-edge">
                {items.map((item, i) => (
                    <li key={i}>{item}</li>
                ))}
            </ul>
        </div>
    );
}

function QuestionReview({ question }: { question: InterviewQuestion }) {
    const { feedback } = question;
    return (
        <section
            id={`question-${question.number}`}
            aria-labelledby={`title-${question.number}`}
            className="scroll-mt-6 border-t border-ink-edge pt-8"
        >
            <div className="flex items-baseline justify-between gap-6 text-ink-soft">
                <span>
                    Question {question.number}, {typeLabel(question.category).toLowerCase()}
                </span>
                {feedback && (
                    <span className="whitespace-nowrap">
                        <span className="text-xl font-semibold tabular-nums text-ink">
                            {feedback.overall_score}
                        </span>{' '}
                        {scoreWord(feedback.overall_score)}
                    </span>
                )}
            </div>
            <h2 id={`title-${question.number}`} className="mt-1 max-w-[65ch] text-xl leading-snug">
                {question.text}
            </h2>

            {feedback ? (
                <div className="mt-4 max-w-[70ch] space-y-7 leading-relaxed">
                    <details>
                        <summary className="link w-fit cursor-pointer">Your answer</summary>
                        <p className="mt-3 whitespace-pre-line break-words rounded-xl bg-paper p-5">
                            {question.answer}
                        </p>
                    </details>
                    <p className="text-lg leading-relaxed">{feedback.summary}</p>
                    <Points title="What worked" items={feedback.strengths} />
                    <Points title="What to change" items={feedback.improvements} />
                    {feedback.example_answer && (
                        <div>
                            <h3>A stronger version could sound like this</h3>
                            <p className="mt-2 whitespace-pre-line rounded-xl bg-pine-soft p-5">
                                {feedback.example_answer}
                            </p>
                        </div>
                    )}
                </div>
            ) : (
                <div className="mt-4 max-w-[70ch] space-y-6">
                    <p className="text-ink-soft">You skipped this one, so it counts as 0.</p>
                    <Points title="A good answer covers" items={question.key_points ?? []} />
                </div>
            )}
        </section>
    );
}

export default function Results({ interview }: { interview: InterviewDetail }) {
    const { questions } = interview;
    const score = interview.overall_score ?? 0;
    const scored = questions.filter(isScored);
    const weakest = [...scored].sort(
        (a, b) => a.feedback.overall_score - b.feedback.overall_score
    )[0];
    const isSample = scored.some((q) => q.feedback.llm_provider?.startsWith('fake'));

    return (
        <article>
            {isSample && (
                <div className="mb-8">
                    <Message kind="notice">
                        This is sample feedback. No AI read these answers, so the scores mean
                        nothing.
                    </Message>
                </div>
            )}
            <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
                <div className="min-w-0">
                    <h1 className="break-words text-3xl">{interview.title}</h1>
                    <p className="mt-2 text-ink-soft">
                        {interview.completed_at && `${formatDate(interview.completed_at)}, `}
                        {typeLabel(interview.interview_type).toLowerCase()} questions,{' '}
                        {formatMinutes(interview.total_duration_seconds)} of answering
                    </p>
                </div>
                <Link to="/interviews/new" state={{ job: sameJob(interview) }} className="btn-quiet">
                    <RotateCcw aria-hidden className="h-5 w-5" />
                    Practise this job again
                </Link>
            </div>

            <div className="mt-10 grid gap-10 lg:grid-cols-[1fr_18rem] lg:gap-14">
                <div className="space-y-6 lg:order-last lg:pt-1">
                    <div>
                        <h2 className="text-2xl">
                            {score} out of 100
                            <span className="block text-base">{scoreWord(score)}</span>
                        </h2>
                        <p className="mt-2 text-sm text-ink-soft">
                            The average of all {questions.length} questions. Content counts for half
                            of each score, clarity and structure for a quarter each.
                        </p>
                    </div>
                    {weakest?.feedback.improvements[0] && (
                        <div>
                            <h2>Work on this first</h2>
                            <p className="mt-1">{weakest.feedback.improvements[0]}</p>
                            <a
                                href={`#question-${weakest.number}`}
                                className="link mt-2 inline-block text-sm"
                            >
                                See question {weakest.number}
                            </a>
                        </div>
                    )}
                </div>
                <ScoreTable questions={questions} />
            </div>

            <div className="mt-14 space-y-12">
                {questions.map((q) => (
                    <QuestionReview key={q.id} question={q} />
                ))}
            </div>
        </article>
    );
}
