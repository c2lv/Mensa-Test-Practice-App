import { TestConfig, TestMode, TestResult, TestSet } from '../models/types';
import { TestRepository } from './testRepository';

// 실서버 연동용. 서버가 준비되면 BASE_URL을 채우고 repositories/index.ts에서 교체한다.
const BASE_URL = 'https://api.example.com'; // TODO: 실제 서버 주소

export class ApiRepository implements TestRepository {
  async getTest(mode: TestMode, config?: TestConfig): Promise<TestSet> {
    const url =
      mode === 'custom'
        ? `${BASE_URL}/tests/custom`
        : `${BASE_URL}/tests/${mode}`;
    const res = await fetch(url, {
      method: config ? 'POST' : 'GET',
      headers: { 'Content-Type': 'application/json' },
      body: config ? JSON.stringify(config) : undefined,
    });
    if (!res.ok) throw new Error(`getTest 실패: ${res.status}`);
    return (await res.json()) as TestSet;
  }

  async submitAnswers(attemptId: string, answers: number[]): Promise<TestResult> {
    const res = await fetch(`${BASE_URL}/attempts/${attemptId}/submit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers }),
    });
    if (!res.ok) throw new Error(`submitAnswers 실패: ${res.status}`);
    return (await res.json()) as TestResult;
  }

  async hasSpecialTest(): Promise<boolean> {
    try {
      const res = await fetch(`${BASE_URL}/events/special`);
      if (!res.ok) return false;
      const data = await res.json();
      return Boolean(data.active);
    } catch {
      return false;
    }
  }
}
