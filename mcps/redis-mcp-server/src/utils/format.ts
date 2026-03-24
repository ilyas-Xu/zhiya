import { CHARACTER_LIMIT } from "../constants.js";
import type { JsonValue } from "../types.js";

function stringify(value: unknown): string {
  return JSON.stringify(value, null, 2);
}

export function truncateText(text: string): string {
  if (text.length <= CHARACTER_LIMIT) {
    return text;
  }

  return `${text.slice(0, CHARACTER_LIMIT)}\n... [truncated ${text.length - CHARACTER_LIMIT} chars]`;
}

export function toTextContent(value: unknown, responseFormat: "markdown" | "json"): string {
  if (responseFormat === "json") {
    return truncateText(stringify(value));
  }

  if (typeof value === "string") {
    return truncateText(value);
  }

  return truncateText(stringify(value));
}

export function formatValue(value: JsonValue | null): string {
  if (value === null) {
    return "null";
  }

  if (typeof value === "string") {
    return value;
  }

  return JSON.stringify(value, null, 2);
}
