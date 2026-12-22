/** Words for the values the backend uses. */

import type { InterviewCreate, InterviewDetail, InterviewType } from '../types/interview';

export const TYPES: { value: InterviewType; label: string; hint: string }[] = [
    { value: 'mixed', label: 'Mixed', hint: 'A bit of everything' },
    { value: 'behavioral', label: 'Behavioural', hint: 'How you work and deal with people' },
    { value: 'technical', label: 'Technical', hint: 'The knowledge the job needs' },
    { value: 'system_design', label: 'System design', hint: 'Planning larger software systems' },
];

export const LEVELS = [
    { value: 2, label: 'Entry level or internship' },
    { value: 4, label: 'Junior' },
    { value: 6, label: 'Mid-level' },
    { value: 8, label: 'Senior' },
    { value: 10, label: 'Lead or expert' },
];

export const typeLabel = (type: string): string =>
    TYPES.find((t) => t.value === type)?.label ??
    type.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());

/** The same bands the AI is told to score by. */
export function scoreWord(score: number): string {
    if (score >= 90) return 'Excellent';
    if (score >= 70) return 'Solid';
    if (score >= 50) return 'Partly there';
    if (score >= 20) return 'Needs work';
    return 'Off the mark';
}

export const formatDate = (iso: string): string =>
    new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });

export function formatMinutes(seconds: number): string {
    if (seconds < 60) return 'under a minute';
    const minutes = Math.round(seconds / 60);
    return minutes === 1 ? '1 minute' : `${minutes} minutes`;
}

/** Fills in the new interview form to practise for the same job again. */
export const sameJob = (interview: InterviewDetail): InterviewCreate => ({
    target_role: interview.target_role ?? '',
    target_company: interview.target_company ?? undefined,
    job_description: interview.job_description ?? undefined,
    interview_type: interview.interview_type,
    difficulty_level: interview.difficulty_level,
});
