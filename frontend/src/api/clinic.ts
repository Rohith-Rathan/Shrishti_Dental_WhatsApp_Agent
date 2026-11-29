import { request } from './client';
import type { ClinicProfile } from './types';

export function getClinic(): Promise<ClinicProfile> {
  return request<ClinicProfile>('/api/v1/clinic', { waking: true });
}
