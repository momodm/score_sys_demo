import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  listAdminProgramsApi,
  listExpertProgramsApi,
  saveExpertScoreApi,
  submitExpertScoresApi,
  updateAdminProgramStatusApi,
  type ProgramDto,
} from '@/api/scoring'

export interface Program {
  id: number
  assignmentId?: number
  code: string
  name: string
  group: string
  teamType: string
  school: string
}

export interface ProgramWithScore extends Program {
  status: number
  score: number | null
  award: string | null
  majorCategory: string
  subCategory: string
  participantCount: number
  judges: { name: string; score: number | null }[]
}

type LoadMode = 'expert' | 'admin' | null

function toNumber(value: number | string | null | undefined): number | null {
  if (value === null || value === undefined || value === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

function normalizeProgram(item: ProgramDto): ProgramWithScore {
  return {
    id: item.id,
    assignmentId: item.assignmentId,
    code: item.code,
    name: item.name,
    group: item.group || '—',
    teamType: item.teamType || '—',
    school: item.school || item.schoolName || '',
    status: Number(item.status ?? 0),
    score: toNumber(item.score),
    award: item.award ?? null,
    majorCategory: item.majorCategory || '—',
    subCategory: item.subCategory || item.detailCategory || '—',
    participantCount: item.participantCount ?? 0,
    judges: item.judges ?? [],
  }
}

export const useScoreStore = defineStore('score', () => {
  const programs = ref<ProgramWithScore[]>([])
  const loading = ref(false)
  const keyword = ref('')
  const school = ref('')
  const filterStatus = ref<number | null>(null)
  const selectedCodes = ref<string[]>([])
  const editingScores = ref<Record<string, number>>({})
  const judgeOverrides = ref<Record<string, number | null>>({})
  const loadMode = ref<LoadMode>(null)

  const allPrograms = computed(() => programs.value)

  const filteredPrograms = computed<ProgramWithScore[]>(() => {
    let list = allPrograms.value
    if (keyword.value) {
      const kw = keyword.value.trim()
      const upper = kw.toUpperCase()
      list = list.filter(d => d.name.includes(kw) || d.code.includes(upper))
    }
    if (school.value) {
      list = list.filter(d => d.school.includes(school.value.trim()))
    }
    if (filterStatus.value !== null) {
      list = list.filter(d => d.status === filterStatus.value)
    }
    return list
  })

  function replacePrograms(items: ProgramDto[]) {
    programs.value = items.map(normalizeProgram)
    const nextScores: Record<string, number> = {}
    for (const item of programs.value) {
      if (item.status === 0) {
        nextScores[item.code] = item.score ?? editingScores.value[item.code] ?? 80
      }
    }
    editingScores.value = { ...editingScores.value, ...nextScores }
  }

  async function loadExpertPrograms() {
    loading.value = true
    try {
      const result = await listExpertProgramsApi()
      replacePrograms(result.list)
      loadMode.value = 'expert'
    } finally {
      loading.value = false
    }
  }

  async function loadAdminPrograms() {
    loading.value = true
    try {
      const result = await listAdminProgramsApi()
      replacePrograms(result.list)
      loadMode.value = 'admin'
    } finally {
      loading.value = false
    }
  }

  async function reloadCurrent() {
    if (loadMode.value === 'admin') {
      await loadAdminPrograms()
    } else {
      await loadExpertPrograms()
    }
  }

  function findProgram(code: string) {
    const program = programs.value.find(item => item.code === code)
    if (!program) throw new Error('未找到节目')
    return program
  }

  async function submitScore(code: string, score: number) {
    const program = findProgram(code)
    await saveExpertScoreApi(program.id, score)
    await reloadCurrent()
  }

  async function submitToFinal(code: string) {
    const program = findProgram(code)
    const score = program.score ?? editingScores.value[code]
    if (score === null || score === undefined) throw new Error('请先保存评分')
    await submitExpertScoresApi([{ programId: program.id, score }])
    await reloadCurrent()
  }

  async function batchSubmit() {
    const items = selectedCodes.value.map(code => {
      const program = findProgram(code)
      const score = program.score ?? editingScores.value[code]
      if (score === null || score === undefined) throw new Error(`请先填写 ${program.code} 的分数`)
      return { programId: program.id, score }
    })
    if (!items.length) return
    await submitExpertScoresApi(items)
    selectedCodes.value = []
    await reloadCurrent()
  }

  async function markAbandoned(code: string) {
    if (loadMode.value !== 'admin') throw new Error('专家端不能标记弃赛，请联系管理员处理')
    const program = findProgram(code)
    await updateAdminProgramStatusApi(program.id, -2)
    await loadAdminPrograms()
  }

  async function requestRescore(code: string) {
    if (loadMode.value !== 'admin') throw new Error('专家端不能重评，请联系管理员处理')
    const program = findProgram(code)
    await updateAdminProgramStatusApi(program.id, 0)
    await loadAdminPrograms()
  }

  async function markSameSchoolAvoid() {
    throw new Error('同校回避由后端规则自动判断，当前页面不支持手动设置')
  }

  function resetJudgeScore(code: string, judgeName: string) {
    const key = `${code}|${judgeName}`
    judgeOverrides.value = { ...judgeOverrides.value, [key]: null }
  }

  return {
    programs,
    loading,
    keyword,
    school,
    filterStatus,
    selectedCodes,
    editingScores,
    allPrograms,
    filteredPrograms,
    judgeOverrides,
    loadExpertPrograms,
    loadAdminPrograms,
    submitScore,
    markAbandoned,
    markSameSchoolAvoid,
    requestRescore,
    submitToFinal,
    batchSubmit,
    resetJudgeScore,
  }
})
