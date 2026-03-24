export type JsonPrimitive = string | number | boolean | null;

export type JsonValue = JsonPrimitive | JsonValue[] | { [key: string]: JsonValue };

export interface RedisScanResult {
  readonly cursor: string;
  readonly keys: string[];
  readonly count: number;
}

export interface RedisKeySummary {
  readonly key: string;
  readonly exists: boolean;
  readonly type: string | null;
  readonly ttlSeconds: number | null;
  readonly size: number | null;
  readonly truncated: boolean;
  readonly value: JsonValue | null;
}

export interface RedisCommandSummary {
  readonly command: string;
  readonly args: string[];
  readonly result: JsonValue;
  readonly truncated: boolean;
}
