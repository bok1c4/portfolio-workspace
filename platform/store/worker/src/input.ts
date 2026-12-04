// Checks of a call's input. A failed check is a 400 that names the field
// (design, "The count store Worker", Errors column). No check copies a
// visitor's address into its message (R-053).

export class BadInput extends Error {
  constructor(
    readonly field: string,
    message: string,
  ) {
    super(message);
  }
}

export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Obj = { [key: string]: Json };

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const DAY = /^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
const MONTH = /^\d{4}-(0[1-9]|1[0-2])$/;

export const MAX_TOKENS = 10_000_000;

export function isObj(v: unknown): v is Obj {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

export function str(body: Obj, field: string, max = 200): string {
  const v = body[field];
  if (typeof v !== "string" || v.length === 0 || v.length > max) {
    throw new BadInput(field, `${field} must be a non-empty text of at most ${max} characters`);
  }
  return v;
}

export function uuid(body: Obj, field: string): string {
  const v = body[field];
  if (typeof v !== "string" || !UUID.test(v)) {
    throw new BadInput(field, `${field} must be a UUID`);
  }
  return v.toLowerCase();
}

export function oneOf<T extends string>(body: Obj, field: string, allowed: readonly T[]): T {
  const v = body[field];
  if (typeof v !== "string" || !(allowed as readonly string[]).includes(v)) {
    throw new BadInput(field, `${field} must be one of: ${allowed.join(", ")}`);
  }
  return v as T;
}

export function count(body: Obj, field: string, max = MAX_TOKENS): number {
  const v = body[field];
  if (typeof v !== "number" || !Number.isInteger(v) || v < 0 || v > max) {
    throw new BadInput(field, `${field} must be a whole number from 0 to ${max}`);
  }
  return v;
}

export function bool(body: Obj, field: string, fallback: boolean): boolean {
  const v = body[field];
  if (v === undefined) return fallback;
  if (typeof v !== "boolean") throw new BadInput(field, `${field} must be true or false`);
  return v;
}

export function absent(body: Obj, field: string, why: string): void {
  if (body[field] !== undefined) throw new BadInput(field, `${field} ${why}`);
}

export function validDay(v: unknown): v is string {
  if (typeof v !== "string" || !DAY.test(v)) return false;
  const d = new Date(`${v}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === v;
}

export function day(body: Obj, field: string): string {
  const v = body[field];
  if (!validDay(v)) throw new BadInput(field, `${field} must be a date written YYYY-MM-DD`);
  return v;
}

export function month(body: Obj, field: string): string {
  const v = body[field];
  if (typeof v !== "string" || !MONTH.test(v)) {
    throw new BadInput(field, `${field} must be a month written YYYY-MM`);
  }
  return v;
}

export function list(body: Obj, field: string, max: number): Json[] {
  const v = body[field];
  if (!Array.isArray(v) || v.length === 0 || v.length > max) {
    throw new BadInput(field, `${field} must be a list of 1 to ${max} entries`);
  }
  return v;
}

export function entry(v: Json, field: string): Obj {
  if (!isObj(v)) throw new BadInput(field, `${field} must be an object`);
  return v;
}

export function numberOrNull(body: Obj, field: string, path: string): number | null {
  const v = body[field];
  if (v === null || v === undefined) return null;
  if (typeof v !== "number" || !Number.isFinite(v) || v < 0) {
    throw new BadInput(path, `${path} must be a number of at least 0, or null`);
  }
  return v;
}

export function scalar(body: Obj, field: string, path: string): number | string | null {
  const v = body[field];
  if (v === null || v === undefined) return null;
  if (typeof v === "number" && Number.isFinite(v)) return v;
  if (typeof v === "string" && v.length <= 200) return v;
  throw new BadInput(path, `${path} must be a number, a text or null`);
}
