import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import type { FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { interviewKeys, interviewsApi } from '../api/interviews';
import Message from '../components/Message';
import Working from '../components/Working';
import { usePageTitle } from '../hooks/usePageTitle';
import { LEVELS, TYPES } from '../lib/labels';
import type { InterviewCreate } from '../types/interview';

const MAX_DESCRIPTION = 20_000;

export default function NewInterviewPage() {
    usePageTitle('New interview');
    const navigate = useNavigate();
    const queryClient = useQueryClient();
    const previous: InterviewCreate | undefined = useLocation().state?.job;

    const [role, setRole] = useState(previous?.target_role ?? '');
    const [company, setCompany] = useState(previous?.target_company ?? '');
    const [description, setDescription] = useState(previous?.job_description ?? '');
    const [type, setType] = useState(previous?.interview_type ?? 'mixed');
    const [level, setLevel] = useState(previous?.difficulty_level ?? 6);
    const tooLong = description.length > MAX_DESCRIPTION;

    // If this fails the form still works, and the server checks the limit anyway
    const { data: allowance } = useQuery({
        queryKey: interviewKeys.allowance,
        queryFn: interviewsApi.allowance,
        refetchOnMount: 'always',
    });
    const noneLeft = allowance?.remaining === 0;

    const creation = useMutation({
        mutationFn: () =>
            interviewsApi.create({
                target_role: role,
                target_company: company.trim() || undefined,
                job_description: description.trim() || undefined,
                interview_type: type,
                difficulty_level: level,
            }),
        onSuccess: (interview) => {
            queryClient.setQueryData(interviewKeys.detail(interview.id), interview);
            void queryClient.invalidateQueries({ queryKey: interviewKeys.list });
        },
        onSettled: () => queryClient.invalidateQueries({ queryKey: interviewKeys.allowance }),
    });

    const submit = (event: FormEvent) => {
        event.preventDefault();
        if (tooLong || noneLeft) return;
        // Passed here, not above, so that it only runs if the user is still on this page
        creation.mutate(undefined, {
            onSuccess: (interview) => navigate(`/interviews/${interview.id}`, { replace: true }),
        });
    };

    if (creation.isPending) {
        return (
            <Working title="Writing your questions">
                <p>
                    Five questions for {role.trim()}
                    {company.trim() && ` at ${company.trim()}`}. This usually takes less than a
                    minute.
                </p>
            </Working>
        );
    }

    return (
        <form onSubmit={submit} className="max-w-2xl">
            <h1 className="text-3xl">New interview</h1>
            <p className="mt-2 text-ink-soft">
                Five questions, answered in writing. The more you say about the job, the closer the
                questions get.
            </p>
            {noneLeft && (
                <div className="mt-6">
                    <Message kind="notice">{allowance.reason}</Message>
                </div>
            )}

            <div className="mt-8 space-y-7">
                <div className="grid gap-x-5 gap-y-7 sm:grid-cols-2">
                    <div>
                        <label htmlFor="role" className="mb-1.5 block font-medium">
                            Job title
                        </label>
                        <input
                            id="role"
                            required
                            pattern=".*\S.*"
                            title="Enter a job title"
                            maxLength={255}
                            className="field"
                            placeholder="For example, backend developer"
                            value={role}
                            onChange={(e) => setRole(e.target.value)}
                        />
                    </div>
                    <div>
                        <label htmlFor="company" className="mb-1.5 block font-medium">
                            Company <span className="font-normal text-ink-soft">(optional)</span>
                        </label>
                        <input
                            id="company"
                            maxLength={255}
                            className="field"
                            value={company}
                            onChange={(e) => setCompany(e.target.value)}
                        />
                    </div>
                </div>

                <div>
                    <label htmlFor="description" className="mb-1.5 block font-medium">
                        Job description{' '}
                        <span className="font-normal text-ink-soft">(recommended)</span>
                    </label>
                    <textarea
                        id="description"
                        className="field min-h-52 resize-y leading-relaxed"
                        placeholder="Paste the text of the job posting"
                        aria-describedby={tooLong ? 'description-error' : undefined}
                        aria-invalid={tooLong}
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                    />
                    {tooLong && (
                        <p id="description-error" className="mt-2 text-danger">
                            That is {(description.length - MAX_DESCRIPTION).toLocaleString('en-GB')}{' '}
                            characters too long. Keep the duties and requirements and cut the rest.
                        </p>
                    )}
                </div>

                <fieldset>
                    <legend className="mb-1.5 font-medium">Kind of questions</legend>
                    <div className="grid gap-2 sm:grid-cols-2">
                        {TYPES.map((option) => (
                            <label
                                key={option.value}
                                className="flex cursor-pointer gap-3 rounded-lg border border-ink-edge bg-paper px-4 py-3 transition-colors duration-150 hover:border-ink-soft has-[:checked]:border-pine has-[:checked]:bg-pine-soft"
                            >
                                <input
                                    type="radio"
                                    name="type"
                                    className="mt-1 h-4 w-4 shrink-0"
                                    checked={type === option.value}
                                    onChange={() => setType(option.value)}
                                />
                                <span>
                                    <span className="block font-medium">{option.label}</span>
                                    <span className="block text-sm text-ink-soft">
                                        {option.hint}
                                    </span>
                                </span>
                            </label>
                        ))}
                    </div>
                </fieldset>

                <div>
                    <label htmlFor="level" className="mb-1.5 block font-medium">
                        Level
                    </label>
                    <select
                        id="level"
                        className="field sm:w-72"
                        value={level}
                        onChange={(e) => setLevel(Number(e.target.value))}
                    >
                        {LEVELS.map((option) => (
                            <option key={option.value} value={option.value}>
                                {option.label}
                            </option>
                        ))}
                    </select>
                </div>
            </div>

            <div className="mt-9 space-y-5">
                {creation.error && !noneLeft && <Message>{creation.error.message}</Message>}
                <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
                    <button
                        type="submit"
                        className="btn-primary w-full sm:w-auto"
                        disabled={tooLong || noneLeft}
                    >
                        Write my questions
                    </button>
                    {allowance && !noneLeft && allowance.remaining <= 2 && (
                        <p className="text-ink-soft">
                            {allowance.remaining === 1
                                ? 'This is your last interview for now.'
                                : 'You have 2 interviews left for now.'}
                        </p>
                    )}
                </div>
            </div>
        </form>
    );
}
