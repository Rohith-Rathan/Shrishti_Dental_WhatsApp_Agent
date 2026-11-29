/** MSW handlers built from contracts/api.md examples. */
import { http, HttpResponse } from 'msw';
import type {
  CampaignListResponse,
  CampaignSummary,
  ChatRequest,
  ChatResponse,
  ClinicProfile,
  HealthResponse,
  SendCampaignResponse,
} from '../../src/api/types';

export const API = 'http://localhost:8000';

const buttons = [
  { id: 'interested', label: "I'm Interested", action: 'campaign_interested' },
  { id: 'not_interested', label: 'Not Interested', action: 'campaign_not_interested' },
] as CampaignSummary['buttons'];

export const campaignsFixture: CampaignSummary[] = [
  {
    id: 'free-dental-checkup-camp',
    title: 'Free Dental Check-up Camp',
    type: 'event',
    status: 'demo_active',
    message_text:
      'Srishti Dental Clinic is hosting a Free Dental Check-up Camp. Would you like to know more or reserve a sample demo slot?',
    validity: {
      start: '2026-12-01',
      end: '2026-12-12',
      display: '1 December 2026 to 12 December 2026',
    },
    buttons,
    is_demo: true,
  },
  {
    id: 'teeth-whitening-festive-offer',
    title: 'Teeth Whitening Festive Offer',
    type: 'discount_offer',
    status: 'demo_active',
    message_text:
      'Get ready for a brighter smile with our simulated Teeth Whitening Festive Offer. Would you like to see the offer details?',
    validity: {
      start: '2026-12-01',
      end: '2026-12-31',
      display: '1 December 2026 to 31 December 2026',
    },
    buttons,
    is_demo: true,
  },
  {
    id: 'braces-aligners-consultation',
    title: 'Braces and Aligners Consultation',
    type: 'consultation_offer',
    status: 'demo_active',
    message_text:
      'Thinking about straighter teeth? Explore a free braces and aligners consultation with Dr. A. Manasa as part of this simulated campaign.',
    validity: {
      start: '2026-12-01',
      end: '2026-12-31',
      display: '1 December 2026 to 31 December 2026',
    },
    buttons,
    is_demo: true,
  },
];

export const clinicFixture: ClinicProfile = {
  name: 'Srishti Dental Clinic',
  taglines: [
    'Transforming Your Smile, Transforming Your Life.',
    'Creating Beautiful Smiles, One Patient At a Time',
    'Experience Painless Dentistry, Enjoy a Healthy Smile.',
  ],
  founded: 2015,
  doctor: { name: 'Dr. A. Manasa', role: 'Founder and lead dentist' },
  address:
    '1st Floor, K.R.B. House, H. No. 1-65/29, Road No. 9, Kakatiya Hills, Madhapur, Hyderabad - 500 081',
  phones: ['73861 02171', '73861 02124', '040 484 431 46'],
  whatsapp: '+91 73861 02171',
  timezone: 'Asia/Kolkata',
  hours: [
    { day: 'Monday', closed: true, open: null, close: null },
    ...['Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'].map((day) => ({
      day,
      closed: false,
      open: '09:00',
      close: '20:00',
    })),
    { day: 'Sunday', closed: false, open: '11:00', close: '17:00' },
  ],
  service_categories: [
    { name: 'Pain Relief', treatments: ['Root Canal Treatment (RCT)', 'Wisdom Tooth Removal'] },
    { name: 'Cosmetic Dentistry', treatments: ['Braces', 'Teeth Whitening'] },
  ],
  booking_methods: ['WhatsApp', 'Phone call', 'Book An Appointment button on the clinic website'],
  website_highlights: ['6000+ smiles transformed', '7400+ teeth saved'],
};

export const healthFixture: HealthResponse = {
  status: 'ok',
  version: '1.0.0',
  environment: 'test',
  knowledge: { clinic_loaded: true, campaign_count: 3, data_status: 'DEMO_ONLY_NOT_VERIFIED' },
  llm: { provider: 'fake', model: 'claude-haiku-5-5', configured: true },
  session_store: { type: 'in_memory', active_sessions: 0, ttl_minutes: 60 },
  time: new Date().toISOString(),
};

let seq = 0;
const id = () => `msg_test_${++seq}`;
const now = () => new Date().toISOString();

export function chatReply(
  body: ChatRequest,
  text: string,
  extra: Partial<ChatResponse> = {},
): ChatResponse {
  const label =
    body.action?.type === 'campaign_interested'
      ? "I'm Interested"
      : body.action?.type === 'campaign_not_interested'
        ? 'Not Interested'
        : (body.message ?? '');
  return {
    session_id: body.session_id,
    user_message: {
      id: id(),
      role: 'patient',
      kind: body.action ? 'campaign_reply' : 'text',
      text: label,
      created_at: now(),
      client_message_id: body.client_message_id ?? null,
    },
    reply: {
      id: id(),
      role: 'clinic',
      kind: 'text',
      text,
      created_at: now(),
      source: 'llm',
      campaign_id: null,
    },
    route: 'clinic_question',
    active_campaign_id: null,
    campaign_states: {},
    session_created: false,
    ...extra,
  };
}

export const handlers = [
  http.get(`${API}/api/v1/health`, () => HttpResponse.json(healthFixture)),
  http.get(`${API}/api/v1/clinic`, () => HttpResponse.json(clinicFixture)),
  http.get(`${API}/api/v1/campaigns`, () =>
    HttpResponse.json<CampaignListResponse>({
      data_status: 'DEMO_ONLY_NOT_VERIFIED',
      disclaimer:
        'All campaigns are simulated demo data, not confirmed Srishti Dental Clinic offers.',
      campaigns: campaignsFixture,
    }),
  ),
  http.post(`${API}/api/v1/campaigns/:id/send`, async ({ params, request }) => {
    const body = (await request.json()) as { session_id: string };
    const campaign = campaignsFixture.find((c) => c.id === params.id)!;
    return HttpResponse.json<SendCampaignResponse>({
      session_id: body.session_id,
      message: {
        id: id(),
        role: 'clinic',
        kind: 'campaign',
        text: campaign.message_text,
        created_at: now(),
        campaign: {
          id: campaign.id,
          title: campaign.title,
          is_demo: true,
          buttons: campaign.buttons,
        },
      },
      active_campaign_id: campaign.id,
      session_created: false,
    });
  }),
  http.post(`${API}/api/v1/chat`, async ({ request }) => {
    const body = (await request.json()) as ChatRequest;
    const text = body.action
      ? body.action.type === 'campaign_interested'
        ? 'Thanks for your interest! _Note: this is a simulated demo offer. Dates, prices and slots are illustrative, not a confirmed clinic offer. Please confirm with the clinic on +91 73861 02171._'
        : "No problem, thank you for letting us know. We won't send you more about this offer."
      : "We're open Tuesday to Saturday from 9:00 AM to 8:00 PM (IST).";
    return HttpResponse.json(chatReply(body, text));
  }),
  http.delete(`${API}/api/v1/sessions/:id`, () => new HttpResponse(null, { status: 204 })),
];

export function errorResponse(
  status: number,
  code: string,
  details?: { field: string; issue: string }[],
  headers?: Record<string, string>,
) {
  return HttpResponse.json(
    {
      error: {
        code,
        message: `${code} message`,
        request_id: 'req-1',
        ...(details ? { details } : {}),
      },
    },
    { status, headers },
  );
}
