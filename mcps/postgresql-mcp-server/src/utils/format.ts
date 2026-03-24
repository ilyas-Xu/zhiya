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

export function formatTable(rows: Array<Record<string, JsonValue>>): string {
  if (!rows.length) {
    return "No rows returned.";
  }

  return rows.map((row, index) => `Row ${index + 1}: ${JSON.stringify(row, null, 2)}`).join("\n\n");
}
