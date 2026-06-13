// 클라이언트 데이터 모델. 정답 키는 서버에만 있고 여기로 내려오지 않는다.

export type TestMode = 'daily' | 'mock' | 'custom' | 'special';

export type Difficulty = 'easy' | 'medium' | 'hard';

export interface Question {
  questionId: string;
  questionImageUrl: string;
  // 보기 이미지 4개. 정답 정보는 포함하지 않는다.
  optionImageUrls: [string, string, string, string];
}

export interface TestSet {
  attemptId: string;
  mode: TestMode;
  timeLimitSec: number | null; // null = 시간 무제한
  questions: Question[];
}

export interface TestConfig {
  count: number;
  timeLimitSec: number | null;
  difficulty: Difficulty;
}

export interface TestResult {
  attemptId: string;
  mode: TestMode;
  total: number;
  correct: number;
  durationSec: number;
}

export interface HistoryItem {
  attemptId: string;
  mode: TestMode;
  correct: number;
  total: number;
  durationSec: number;
  date: string; // ISO 문자열
}

export const MODE_LABELS: Record<TestMode, string> = {
  daily: '일일 테스트',
  mock: '모의 테스트',
  custom: '커스텀 테스트',
  special: '특별 테스트',
};
