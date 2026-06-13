import AsyncStorage from '@react-native-async-storage/async-storage';
import { HistoryItem } from '../models/types';

const KEY = 'mensa.history';

export async function loadHistory(): Promise<HistoryItem[]> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as HistoryItem[]) : [];
  } catch {
    return [];
  }
}

export async function addHistory(item: HistoryItem): Promise<void> {
  const list = await loadHistory();
  list.unshift(item);
  await AsyncStorage.setItem(KEY, JSON.stringify(list.slice(0, 100)));
}
