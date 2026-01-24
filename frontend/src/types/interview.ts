/**
 * Interview types
 */

export interface Interview {
    id: string;
    user_id: string;
    title: string;
    interview_type: 'behavioral' | 'technical' | 'system_design' | 'mixed';
    status: 'scheduled' | 'in_progress' | 'completed' | 'cancelled';
    target_role?: string;
    target_company?: string;
    difficulty_level: number;
    total_duration_seconds: number;
    overall_score?: number;
    started_at?: string;
    completed_at?: string;
    created_at: string;
}

export interface InterviewCreate {
    title: string;
    interview_type?: string;
    target_role?: string;
    target_company?: string;
    difficulty_level?: number;
}

export interface InterviewUpdate {
    title?: string;
    status?: string;
    notes?: string;
    overall_score?: number;
}

export interface Question {
    id: string;
    text: string;
    category: string;
    difficulty: 'easy' | 'medium' | 'hard';
    expected_duration_seconds: number;
    tags?: string[];
}

export interface Feedback {
    id: string;
    response_id: string;
    overall_score: number;
    content_score: number;
    communication_score: number;
    structure_score: number;
    summary: string;
    strengths: string[];
    improvements: string[];
    detailed_feedback?: string;
    llm_provider?: string;
}
