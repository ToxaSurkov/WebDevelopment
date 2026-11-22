import createClient from 'openapi-fetch';
import type { components, paths } from './schema';

// Эти маршруты есть у обоих вариантов каталога, с SQLite и PostgreSQL.
type CatalogPaths = Pick<paths, '/api/publications' | '/api/publications/{publication_id}'>;
export type Publication = components['schemas']['Publication'];
export type PublicationCreate = components['schemas']['PublicationCreate'];

// Относительные URL идут через Vite proxy на выбранный FastAPI.
export const api = createClient<CatalogPaths>();

export function apiError(response: Response, payload: unknown): Error {
  const detail = payload && typeof payload === 'object' && 'detail' in payload
    ? payload.detail
    : payload;
  const message = typeof detail === 'string' ? detail : JSON.stringify(detail);
  return new Error(`HTTP ${response.status}: ${message ?? 'Ошибка сервера'}`);
}
