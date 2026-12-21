import type {
    Allowance,
    AnswerSave,
    Interview,
    InterviewCreate,
    InterviewDetail,
} from '../types/interview';
import { request } from './client';

const URL = '/api/v1/interviews';

export const interviewsApi = {
    list: () => request<Interview[]>('GET', URL),
    allowance: () => request<Allowance>('GET', `${URL}/allowance`),
    get: (id: string) => request<InterviewDetail>('GET', `${URL}/${id}`),
    create: (data: InterviewCreate) => request<InterviewDetail>('POST', URL, data),
    delete: (id: string) => request<void>('DELETE', `${URL}/${id}`),
    saveAnswer: (id: string, questionId: string, data: AnswerSave) =>
        request<InterviewDetail>('PUT', `${URL}/${id}/questions/${questionId}/answer`, data),
    complete: (id: string) => request<InterviewDetail>('POST', `${URL}/${id}/complete`),
};

/** Cache keys for TanStack Query */
export const interviewKeys = {
    list: ['interviews'] as const,
    allowance: ['allowance'] as const,
    detail: (id: string) => ['interview', id] as const,
};
