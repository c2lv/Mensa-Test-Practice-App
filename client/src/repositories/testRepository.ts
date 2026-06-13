import { TestConfig, TestMode, TestResult, TestSet } from '../models/types';

// 화면은 이 인터페이스만 안다. 뒤에 목이 꽂히든 실서버가 꽂히든 UI는 모른다.
export interface TestRepository {
  getTest(mode: TestMode, config?: TestConfig): Promise<TestSet>;
  submitAnswers(attemptId: string, answers: number[]): Promise<TestResult>;
  hasSpecialTest(): Promise<boolean>;
}
