/**
 * Interviews API functions
 */

import { apiClient } from './client';
import type { AnswerSave, Interview, InterviewCreate, InterviewDetail, InterviewUpdate } from '../types/interview';

export const interviewsApi = {
    list: (token: string): Promise<Interview[]> =>
        apiClient.get('/api/v1/interviews', { token }),

    get: (id: string, token: string): Promise<InterviewDetail> =>
        apiClient.get(`/api/v1/interviews/${id}`, { token }),

    create: (data: InterviewCreate, token: string): Promise<InterviewDetail> =>
        apiClient.post('/api/v1/interviews', data, { token }),

    update: (id: string, data: InterviewUpdate, token: string): Promise<InterviewDetail> =>
        apiClient.patch(`/api/v1/interviews/${id}`, data, { token }),

    saveAnswer: (
        id: string,
        questionId: string,
        data: AnswerSave,
        token: string
    ): Promise<InterviewDetail> =>
        apiClient.put(`/api/v1/interviews/${id}/questions/${questionId}/answer`, data, { token }),

    complete: (id: string, token: string): Promise<InterviewDetail> =>
        apiClient.post(`/api/v1/interviews/${id}/complete`, {}, { token }),

    delete: (id: string, token: string): Promise<void> =>
        apiClient.delete(`/api/v1/interviews/${id}`, { token }),
};
