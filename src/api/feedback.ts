import { apiClient } from './client'

export type FeedbackStatus = 'pending' | 'read' | 'resolved'

export interface FeedbackComment {
  id: string
  created_at: string
  author_name: string
  category: string
  comment: string
  status: FeedbackStatus
  tag?: string
  admin_notes?: string
}

export interface CreateCommentPayload {
  author_name?: string
  category?: string
  comment: string
  tag?: string
}

export async function fetchFeedbackComments(): Promise<FeedbackComment[]> {
  const response = await apiClient.get<FeedbackComment[]>('/api/feedback/comments')
  return response.data
}

export async function syncFeedbackComments(comments: FeedbackComment[]): Promise<FeedbackComment[]> {
  const response = await apiClient.post<FeedbackComment[]>('/api/feedback/sync', { comments })
  return response.data
}

export async function submitFeedbackComment(payload: CreateCommentPayload): Promise<FeedbackComment> {
  const response = await apiClient.post<FeedbackComment>('/api/feedback/comments', payload)
  return response.data
}

export async function updateCommentStatus(
  commentId: string,
  status: FeedbackStatus,
  adminCode: string,
  adminNotes?: string
): Promise<FeedbackComment> {
  const response = await apiClient.patch<FeedbackComment>(`/api/feedback/comments/${commentId}/status`, {
    status,
    admin_notes: adminNotes,
    admin_code: adminCode,
  })
  return response.data
}

export async function deleteFeedbackComment(commentId: string, adminCode: string): Promise<void> {
  await apiClient.delete(`/api/feedback/comments/${commentId}`, {
    params: { admin_code: adminCode },
  })
}

export async function verifyAdminPasscode(adminCode: string): Promise<boolean> {
  try {
    const res = await apiClient.post<{ success: boolean }>('/api/feedback/verify-admin', {
      admin_code: adminCode,
    })
    return res.data?.success === true
  } catch {
    return false
  }
}
