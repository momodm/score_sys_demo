import request from '@/utils/request'
import { ADMIN, EXPERT, EXPORT } from './endpoints'
import { filenameFromDisposition, unwrap } from './http'

export interface ProgramDto {
  id: number
  assignmentId?: number
  code: string
  name: string
  group?: string | null
  teamType?: string | null
  school?: string | null
  schoolName?: string | null
  status: number
  score: number | string | null
  award?: string | null
  majorCategory?: string | null
  subCategory?: string | null
  detailCategory?: string | null
  participantCount?: number
  judges?: { name: string; score: number | null }[]
}

export interface ListResult<T> {
  list: T[]
  page?: number
  pageSize?: number
  total?: number
}

export function listExpertProgramsApi() {
  return unwrap<ListResult<ProgramDto>>(request.get(EXPERT.PROGRAMS))
}

export function saveExpertScoreApi(programId: number, score: number, comment?: string) {
  return unwrap(request.post(EXPERT.SCORES_SAVE, { items: [{ programId, score, comment }] }))
}

export function submitExpertScoresApi(items: { programId: number; score: number; comment?: string }[]) {
  return unwrap(request.post(EXPERT.SCORES_SUBMIT, { items }))
}

export function listAdminProgramsApi() {
  return unwrap<ListResult<ProgramDto>>(request.get(ADMIN.PROGRAMS, { params: { page: 1, pageSize: 10000 } }))
}

export function updateAdminProgramStatusApi(id: number, status: number) {
  return unwrap<ProgramDto>(request.patch(ADMIN.PROGRAM_UPDATE(id), { status }))
}

export async function downloadExportApi(type: string, params: Record<string, string | number | undefined>) {
  const response = await request.get<Blob>(EXPORT.FILE(type), {
    params,
    responseType: 'blob',
  })
  return {
    blob: response.data,
    filename: filenameFromDisposition(response.headers['content-disposition']),
  }
}
