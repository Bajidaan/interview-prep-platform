/**
 * The answers in the interview room. Typing is saved to the server after a short pause;
 * until that has worked, a copy stays in the browser.
 */

import { useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useRef, useState } from 'react';
import { interviewKeys, interviewsApi } from '../api/interviews';
import { readDrafts, writeDrafts } from '../lib/drafts';
import type { Drafts } from '../lib/drafts';
import type { InterviewDetail } from '../types/interview';

const SAVE_DELAY_MS = 1200;

export type SaveState = 'saved' | 'unsaved' | 'saving' | 'failed';

export function useAnswers(interview: InterviewDetail) {
    const { id } = interview;
    const queryClient = useQueryClient();

    // What the server has, by question id
    const stored = useRef<Drafts>({});
    // What the user sees
    const [answers, setAnswers] = useState<Drafts>(() => {
        stored.current = Object.fromEntries(
            interview.questions.map((q) => [q.id, q.answer ?? ''])
        );
        const known = Object.entries(readDrafts(id)).filter(([key]) => key in stored.current);
        return { ...stored.current, ...Object.fromEntries(known) };
    });
    const latest = useRef(answers);
    const seconds = useRef<Record<string, number>>(
        Object.fromEntries(interview.questions.map((q) => [q.id, q.duration_seconds]))
    );
    const [state, setState] = useState<SaveState>('saved');
    const [error, setError] = useState<Error | null>(null);
    const timer = useRef<number>();
    const queue = useRef<Promise<void>>(Promise.resolve());

    const unsaved = useCallback(
        (): Drafts =>
            Object.fromEntries(
                Object.entries(latest.current).filter(([key, text]) => text !== stored.current[key])
            ),
        []
    );

    /** Save everything that changed. One request at a time, so an old text can't win. */
    const save = useCallback((): Promise<void> => {
        window.clearTimeout(timer.current);
        const run = async () => {
            try {
                for (const [questionId, text] of Object.entries(unsaved())) {
                    setState('saving');
                    const updated = await interviewsApi.saveAnswer(id, questionId, {
                        answer: text,
                        duration_seconds: seconds.current[questionId],
                    });
                    stored.current[questionId] = text;
                    queryClient.setQueryData(interviewKeys.detail(id), updated);
                    writeDrafts(id, unsaved());
                }
                setError(null);
                setState(Object.keys(unsaved()).length ? 'unsaved' : 'saved');
            } catch (e) {
                setError(e as Error);
                setState('failed');
                throw e;
            }
        };
        const result = queue.current.then(run);
        queue.current = result.catch(() => undefined);
        return result;
    }, [id, queryClient, unsaved]);

    const change = (questionId: string, text: string) => {
        latest.current = { ...latest.current, [questionId]: text };
        setAnswers(latest.current);
        writeDrafts(id, unsaved());
        setState('unsaved');
        window.clearTimeout(timer.current);
        timer.current = window.setTimeout(() => void save().catch(() => undefined), SAVE_DELAY_MS);
    };

    /** Count time spent on a question. Returns its new total in seconds. */
    const addTime = useCallback((questionId: string, amount: number) => {
        seconds.current[questionId] += amount;
        return seconds.current[questionId];
    }, []);

    // Save drafts left from last time on arrival, and anything still waiting when leaving
    useEffect(() => {
        const saveQuietly = () => void save().catch(() => undefined);
        saveQuietly();
        window.addEventListener('online', saveQuietly);
        return () => {
            window.removeEventListener('online', saveQuietly);
            saveQuietly();
        };
    }, [save]);

    return { answers, change, save, addTime, state, error };
}
