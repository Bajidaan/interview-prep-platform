/**
 * Interview session state store
 */

import { create } from 'zustand';
import type { Interview, Question, Feedback } from '../types/interview';

interface InterviewState {
    currentInterview: Interview | null;
    currentQuestion: Question | null;
    questionIndex: number;
    questions: Question[];
    feedback: Feedback[];
    isRecording: boolean;
    transcript: string;

    setInterview: (interview: Interview) => void;
    setQuestions: (questions: Question[]) => void;
    setCurrentQuestion: (question: Question, index: number) => void;
    addFeedback: (feedback: Feedback) => void;
    setRecording: (isRecording: boolean) => void;
    setTranscript: (transcript: string) => void;
    reset: () => void;
}

const initialState = {
    currentInterview: null,
    currentQuestion: null,
    questionIndex: 0,
    questions: [],
    feedback: [],
    isRecording: false,
    transcript: '',
};

export const useInterviewStore = create<InterviewState>((set) => ({
    ...initialState,

    setInterview: (interview) => set({ currentInterview: interview }),

    setQuestions: (questions) => set({ questions }),

    setCurrentQuestion: (question, index) =>
        set({ currentQuestion: question, questionIndex: index }),

    addFeedback: (feedback) =>
        set((state) => ({ feedback: [...state.feedback, feedback] })),

    setRecording: (isRecording) => set({ isRecording }),

    setTranscript: (transcript) => set({ transcript }),

    reset: () => set(initialState),
}));
