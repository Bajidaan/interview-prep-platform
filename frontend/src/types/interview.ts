/**
 * Interview types, matching backend/app/schemas/interview.py
 */

export type InterviewType = 'behavioral' | 'technical' | 'system_design' | 'mixed';

export interface Interview {
    id: string;
    title: string;
    interview_type: InterviewType;
    status: 'scheduled' | 'in_progress' | 'evaluating' | 'completed' | 'cancelled';
    target_role: string | null;
    target_company: string | null;
    difficulty_level: number;
    total_duration_seconds: number;
    overall_score: number | null;
    notes: string | null;
    started_at: string | null;
    completed_at: string | null;
    created_at: string;
}

export interface InterviewDetail extends Interview {
    job_description: string | null;
    questions: InterviewQuestion[];
}

export interface InterviewQuestion {
    id: string;
    number: number;
    text: string;
    category: string;
    answer: string | null;
    duration_seconds: number;
    /** Hidden until the interview is scored */
    key_points: string[] | null;
    /** Null for skipped questions */
    feedback: Feedback | null;
}

/** Scores are 0-100 */
export interface Feedback {
    overall_score: number;
    content_score: number;
    communication_score: number;
    structure_score: number;
    summary: string;
    strengths: string[];
    improvements: string[];
    example_answer: string | null;
    llm_provider: string | null;
}

export interface InterviewCreate {
    target_role: string;
    job_description?: string;
    target_company?: string;
    title?: string;
    interview_type?: InterviewType;
    difficulty_level?: number;
}

/** How many more interviews the user can set up now */
export interface Allowance {
    remaining: number;
    /** Set when nothing remains */
    reason: string | null;
}

export interface InterviewUpdate {
    title?: string;
    notes?: string;
}

export interface AnswerSave {
    answer: string;
    duration_seconds?: number;
}
