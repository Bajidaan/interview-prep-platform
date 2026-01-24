/**
 * Interviews API functions
 */

import { apiClient } from './client';
import type { Interview, InterviewCreate, InterviewUpdate } from '../types/interview';

export const interviewsApi = {
    list: (token: string): Promise<Interview[]> =>
        apiClient.get('/api/v1/interviews', { token }),

    get: (id: string, token: string): Promise<Interview> =>
        apiClient.get(`/api/v1/interviews/${id}`, { token }),

    create: (data: InterviewCreate, token: string): Promise<Interview> =>
        apiClient.post('/api/v1/interviews', data, { token }),

    update: (id: string, data: InterviewUpdate, token: string): Promise<Interview> =>
        apiClient.patch(`/api/v1/interviews/${id}`, data, { token }),

    delete: (id: string, token: string): Promise<void> =>
        apiClient.delete(`/api/v1/interviews/${id}`, { token }),
};
