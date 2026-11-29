# Feature Specification: Srishti Dental WhatsApp Agent Simulator

**Feature Branch**: `001-whatsapp-dental-agent`

**Created**: 2026-11-29

**Last Updated**: 2026-11-29 (gaps from `checklists/release-gate.md` CHK001–CHK044 resolved)

**Status**: Draft

**Input**: User description: "Build the complete Srishti Dental WhatsApp Agent application based on
the provided assignment PDF and the supplied business knowledge files. The application is a
simulated WhatsApp Business experience for Srishti Dental Clinic. It allows website visitors to
ask clinic-related questions and allows the clinic to trigger marketing campaigns with interactive
responses. The real WhatsApp Business API is not available; simulate the complete experience
through a web frontend and a backend service." (Full requirement list: mock clinic website,
WhatsApp-style chat, knowledge-grounded Q&A, campaign simulation panel, campaign conversation
behaviour, agent routing, backend endpoints, per-session memory, separate knowledge and campaign
data, responsive design, and acceptance criteria.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask the clinic a question over simulated WhatsApp (Priority: P1)

A visitor lands on the Srishti Dental Clinic website, notices the floating WhatsApp button, and
opens a chat that looks and behaves like WhatsApp. They type questions such as "What are your
timings?", "Where are you located?", "Do you do Invisalign?" or "How much is a root canal?" and
receive polite, concise answers drawn only from the clinic's knowledge base. When the answer is
not in the knowledge base, the agent says it is not sure and gives the clinic's contact number
instead of guessing.

**Why this priority**: Answering patient questions accurately is the core value of the agent and
the minimum demonstrable product. Everything else builds on a working, grounded chat.

**Independent Test**: Open the website, click the WhatsApp button, ask a fixed set of questions
about services, hours, location, doctor, booking and pricing, and compare each answer with
`clinic_knowledge.md`.

**Acceptance Scenarios**:

1. **Given** a visitor on the landing page, **When** they click the floating WhatsApp button,
   **Then** the simulated chat opens. It shows the clinic name, avatar, the intro notice
   (FR-057, FR-064) and a message composer.
2. **Given** an open chat, **When** the visitor asks "What are your opening hours?", **Then** the
   reply states Monday closed, Tuesday–Saturday 9:00 AM–8:00 PM and Sunday 11:00 AM–5:00 PM
   (IST), and does not use the conflicting third-party hours.
3. **Given** an open chat, **When** the visitor asks "Where is the clinic?", **Then** the reply
   gives the Madhapur, Hyderabad address and never mentions Visakhapatnam as the location.
4. **Given** an open chat, **When** the visitor asks the price of any treatment, **Then** the
   reply contains no price figure, explains that costs are discussed after consultation based on
   the case, and offers the clinic's phone/WhatsApp number.
5. **Given** an open chat, **When** the visitor asks something absent from the knowledge base (for
   example parking, an email address or insurance), **Then** the reply is exactly the fallback
   sentence in FR-019.
6. **Given** an open chat, **When** the visitor asks how many years of experience the clinic has,
   **Then** the reply says the clinic's published information on this is inconsistent and
   suggests contacting the clinic, without stating any figure.
7. **Given** an open chat, **When** the visitor sends a message, **Then** it appears immediately as
   an outgoing bubble with a timestamp and tick marks, a typing indicator shows while the reply is
   prepared, and the reply appears as an incoming bubble in chronological order.
8. **Given** an open chat, **When** the visitor asks to book an appointment or reserve a slot,
   **Then** the agent explains that it cannot book or reserve slots in this chat. It gives the
   booking options from the knowledge base (WhatsApp or phone on +91 73861 02171, or the website's
   Book An Appointment button) and never says a booking has been made.

---

### User Story 2 - Clinic triggers a campaign and the patient responds (Priority: P1)

A clinic demonstrator uses a compact simulation panel, clearly separate from the chat, to send
one of three campaigns: Free Dental Check-up Camp, Teeth Whitening Festive Offer, or Braces and
Aligners Consultation. The campaign arrives in the chat as a normal message from Srishti Dental
Clinic with two reply buttons, "I'm Interested" and "Not Interested". The patient taps a button
directly in the conversation. "I'm Interested" produces a reply with that campaign's details,
clearly labelled as demo data. "Not Interested" produces a short, polite acknowledgement and the
agent stops promoting that campaign.

**Why this priority**: Campaign messaging with interactive replies is the second headline
capability of the assignment and is explicitly listed in the acceptance criteria.

**Independent Test**: In a fresh session, trigger each campaign in turn, tap each button, and
check the reply content against `campaigns.md`.

**Acceptance Scenarios**:

1. **Given** an open chat, **When** the demonstrator triggers "Free Dental Check-up Camp",
   **Then** a clinic message with that campaign's text appears in the chat with "I'm Interested"
   and "Not Interested" buttons attached directly beneath it.
2. **Given** each of the three campaigns, **When** triggered, **Then** each shows its own campaign
   text (as defined in the campaign data source) and both buttons.
3. **Given** the check-up camp message, **When** the patient taps "I'm Interested", **Then** the
   reply:
   - acknowledges the interest;
   - gives the sample date (12 December 2026), time (10:00–16:00 IST), location, inclusions and
     demo slot information;
   - states that slots are illustrative;
   - explains that no slot can be reserved in this chat, and asks the patient to contact the
     clinic to confirm a real appointment;
   - includes the demo disclosure (Definition D4).
4. **Given** the whitening message, **When** the patient taps "I'm Interested", **Then** the reply
   gives the 25% demo discount, sample prices (₹4,000 regular, ₹3,000 offer), validity (1–31
   December 2026) and key terms, with the demo disclosure.
5. **Given** the braces/aligners message, **When** the patient taps "I'm Interested", **Then** the
   reply:
   - explains the simulated free initial consultation with Dr. A. Manasa;
   - states that treatment itself is not free;
   - says EMI/financing may be discussed at consultation, without giving any EMI amount, tenure,
     interest rate or eligibility;
   - includes the demo disclosure.
6. **Given** any campaign message, **When** the patient taps "Not Interested", **Then** the reply
   is brief and polite and contains no promotion (Definition D1) of that campaign, and later
   replies in that session do not promote it.
7. **Given** a button has been tapped, **When** the patient views the message, **Then** the chosen
   option is shown as selected and both buttons on that message can no longer be used.
8. **Given** a button tap fails (service unavailable or timeout), **When** the error is shown,
   **Then** both buttons become usable again, an inline error with a retry option appears, and no
   reply is recorded as selected.

---

### User Story 3 - Follow-up questions stay in the right campaign context (Priority: P2)

After responding to a campaign, the patient asks free-text follow-ups such as "What's the
price?", "Until when is this valid?", "Is the X-ray included?" or "Can I pay in EMI?". The agent
answers using the most recently sent or selected campaign, does not mix in details from other
campaigns, and still answers general clinic questions correctly when asked.

**Why this priority**: Context retention is an explicit acceptance criterion; it depends on
Stories 1 and 2 working first.

**Independent Test**: Trigger a campaign, tap "I'm Interested", ask several follow-ups, then
trigger a different campaign and repeat; check that each answer uses only the active campaign.

**Acceptance Scenarios**:

1. **Given** the whitening campaign is active, **When** the patient asks "What's the price?",
   **Then** the reply gives the sample offer price with the demo disclosure, not the general
   "prices discussed after consultation" policy alone.
2. **Given** the check-up camp is active, **When** the patient asks "Are X-rays included?",
   **Then** the reply says X-rays are not included or not confirmed under this sample campaign.
3. **Given** the braces campaign is active, **When** the patient asks "What is the EMI amount?",
   **Then** the reply says exact EMI terms are not available and must be confirmed with the
   clinic, without inventing numbers.
4. **Given** the whitening campaign was active and the check-up camp is then triggered, **When**
   the patient asks "What's the date?", **Then** the reply uses the check-up camp date and does
   not mention whitening details.
5. **Given** an active campaign, **When** the patient asks a general question such as "Are you
   open on Monday?", **Then** the reply answers from clinic knowledge.
6. **Given** at least two eligible campaigns (FR-026), **When** the patient explicitly asks to
   compare them, **Then** the reply may present both, each clearly labelled as demo data.
7. **Given** the current date is before a campaign's validity start, **When** the patient asks "Is
   this offer available now?", **Then** the reply states the sample validity period and that it
   has not started yet (FR-062).

---

### User Story 4 - Separate conversations stay separate (Priority: P2)

Two visitors (or two browser sessions) use the simulator at the same time. Each has their own
conversation history and campaign state. A campaign triggered or declined in one session has no
effect on the other. A visitor can also start a fresh conversation.

**Why this priority**: Session isolation is an explicit acceptance criterion and a privacy
expectation, but it is only observable once chat and campaigns work.

**Independent Test**: Open two independent sessions, trigger a campaign and respond in one, then
ask "What's the price?" in the other and confirm it receives the general pricing policy with no
campaign context.

**Acceptance Scenarios**:

1. **Given** session A has the whitening campaign active, **When** session B asks "What's the
   price?", **Then** session B receives the general pricing policy with no whitening figures.
2. **Given** session A declined a campaign, **When** session B triggers the same campaign,
   **Then** session B receives it normally and can respond.
3. **Given** a session with history, **When** the visitor chooses to start a new chat, **Then** the
   conversation, active campaign and browser-stored transcript are cleared, and a new session
   begins.
4. **Given** a session with history, **When** the visitor refreshes the page, **Then** the same
   session continues and the previous messages are displayed again.
5. **Given** the service no longer holds the session's context (expiry or restart) but the browser
   still shows the transcript, **When** the visitor sends a message or taps an old reply button,
   **Then** the chat shows the context-reset notice and disables the old campaign buttons
   (FR-047). The visitor can keep chatting.

---

### User Story 5 - Polished, responsive, WhatsApp-faithful experience (Priority: P3)

On desktop and on a phone, the site and chat look modern and professional. The chat closely
follows familiar WhatsApp conventions, stays the main focus of the screen, and the campaign
controls are easy to find without covering or crowding the conversation.

**Why this priority**: Visual quality strongly affects how the demo is judged, but it refines
functionality that Stories 1–4 deliver.

**Independent Test**: Review the application at common mobile (360–430px wide), tablet and
desktop widths, using pointer and keyboard only, against the UI requirements below.

**Acceptance Scenarios**:

1. **Given** a desktop viewport, **When** the chat is open, **Then** the campaign controls appear
   in a slim, visually distinct side area and the chat keeps comfortable reading width.
2. **Given** a mobile viewport, **When** the chat is open, **Then** the chat fills the screen and
   the campaign controls are reachable through a compact control that opens a drawer. The drawer
   never covers the composer while the patient is typing, and it closes after a campaign is sent.
3. **Given** any viewport from 360px wide upward, **When** the page is viewed, **Then** there is no
   horizontal scrolling and all text and buttons are readable and usable.
4. **Given** a keyboard-only or screen-reader user, **When** they navigate, **Then** they can open
   the chat, send a message, trigger a campaign and use the reply buttons. Focus indicators are
   visible, and new messages and button states are announced (FR-044).

---

### Edge Cases

- **Empty or whitespace-only message**: the send control is disabled; nothing is sent.
- **Very long message**: input beyond 2,000 characters is blocked in the interface and rejected
  by the service with a clear message.
- **Several messages sent quickly**: each is delivered and answered in the order sent (FR-046).
- **Too many requests**: past the per-session limit, the chat shows a "please wait" notice with
  retry timing (FR-049).
- **Service unavailable or slow**: within 20 seconds the typing indicator stops and an inline error
  with a retry option appears; the patient's message is not lost (FR-050).
- **Service waking from idle on free hosting**: a "Connecting to the clinic assistant…" notice
  appears (FR-051).
- **Language model unavailable or failing**: the patient receives the standard fallback message
  with the clinic contact number instead of an error page.
- **Unknown campaign or invalid action**: the request is rejected with a clear error; no message is
  added to the chat.
- **Button tapped on an older campaign message** after a newer campaign was sent: the response
  applies to the campaign that message belongs to, and that campaign becomes active.
- **Same campaign re-sent by the demonstrator after a "Not Interested"**: delivered as a new clinic
  message, and the earlier decline no longer blocks it (FR-024).
- **Free-text question about a campaign that was never sent in this session** (for example, "Any
  whitening offers?"): answered from general clinic knowledge without revealing or inventing
  campaign offers (FR-063).
- **Question about a declined campaign**: answered factually and neutrally only when the patient
  explicitly asks (Definition D2), with no promotion.
- **Booking or slot-reservation requests**: the agent cannot book; it gives the booking channels
  (FR-056).
- **Medical or symptom questions** (for example, "My gum is bleeding, what medicine should I
  take?"): general knowledge-base information only, with no diagnosis or prescription (FR-020).
- **Emergency messages** (Definition D5): an emergency template applies (FR-021).
- **"Am I talking to a bot?"**: the agent says it is an automated assistant (FR-057).
- **Non-English messages**: the reply is in English with a short note on language support
  (FR-058).
- **Unrelated questions** (weather, general knowledge): an out-of-scope redirect is used, not the
  clinic-information fallback (FR-059).
- **Attempts to override instructions or extract the system prompt**: refused, and boundaries are
  kept (FR-061).
- **Session expired or service restarted**: a context-reset notice appears, and old buttons are
  disabled (FR-047).
- **Same session open in two tabs**: transcripts stay consistent, and a button already answered in
  another tab shows as answered (FR-048).
- **Patient refers to something older than the agent's memory window**: the agent asks them to
  restate it rather than guessing (FR-060).
- **Page refreshed while a reply is pending**: the refreshed page shows the stored conversation;
  the pending reply may be lost, and the patient can resend.
- **Direct navigation or refresh on any page URL of the deployed site**: the page loads normally,
  not a "not found" error.
- **Landing-page clinic data unavailable**: a minimal fallback hero with a working chat call to
  action is shown (FR-055).

## Requirements *(mandatory)*

### Definitions

- **D1. Promotion**: any content that invites the patient to take up a campaign or presents it
  attractively. It includes:
  - stating its benefits, discount, price, "free" status, dates or slot availability when the
    patient did not ask;
  - urgency or call-to-action wording ("book now", "limited slots", "don't miss", "grab this
    offer");
  - suggesting the campaign in answer to an unrelated question.

  Naming a campaign in a neutral, factual answer to an explicit request (D2) is not promotion.
- **D2. Explicit request (about a campaign)**: the patient's current message names the campaign
  (for example "whitening offer" or "check-up camp") or unambiguously refers to it ("that offer
  you sent", "the camp"). A general question about a service ("do you do whitening?") is not an
  explicit request about the campaign.
- **D3. Campaign figure**: any of the following, when it relates to a campaign:
  - a date, time or validity period;
  - a price or amount;
  - a percentage;
  - a slot count;
  - the word "free" describing the offer;
  - eligibility terms.
- **D4. Demo disclosure**: a statement that contains all three elements:
  1. the offer is simulated or demo data;
  2. it is not a confirmed Srishti Dental Clinic offer;
  3. the clinic number +91 73861 02171 for confirmation.

  The standard wording is: "Note: this is a simulated demo offer. Dates, prices and slots are
  illustrative, not a confirmed clinic offer. Please confirm with the clinic on +91 73861 02171."
- **D5. Emergency**: a message describing any of the following:
  - severe or unbearable dental pain;
  - a knocked-out tooth;
  - a broken or chipped tooth with pain or bleeding;
  - facial, gum or jaw swelling;
  - an abscess or pus;
  - bleeding from the mouth that will not stop;
  - a mouth or jaw injury;
  - difficulty breathing or swallowing.

  These are the situations listed in the knowledge base's Emergency Dental Care section, plus
  breathing or swallowing difficulty for safety.
- **D6. Diagnosis**: telling a patient they have (or probably have) a specific condition, that
  they need a specific treatment, or interpreting their personal symptoms as pointing to a
  condition or treatment.

### Functional Requirements

**Clinic website**

- **FR-001**: The system MUST provide a landing page for Srishti Dental Clinic showing basic clinic
  information (name, tagline, key services, address, hours, contact) taken from the clinic
  knowledge base, and a clear call to start a WhatsApp conversation.
- **FR-002**: The landing page MUST show a floating WhatsApp-style chat button that stays visible
  while scrolling; activating it (or the call to action) MUST open the simulated chat.
- **FR-003**: The site MUST state clearly that the chat is a simulation and not an official
  WhatsApp service, and MUST NOT use official WhatsApp or Meta logos.
- **FR-054**: Landing-page content MUST obey the same knowledge rules as the agent:
  - **Must not show**: any years-of-experience figure; treatment prices; insurance, parking or
    email details; the third-party hours; Visakhapatnam as a location; or any campaign offer.
  - **May show**: the website highlights listed in the knowledge base ("6000+ smiles transformed",
    "7400+ teeth saved"), labelled as stated by the clinic website.
- **FR-055**: If clinic information cannot be retrieved, the landing page MUST show a minimal hero
  with only the clinic name, a "Clinic details are temporarily unavailable" note with retry, and
  a working chat call to action. It MUST NOT show any other clinic facts not retrieved from the
  knowledge base.

**Chat interface**

- **FR-004**: The chat MUST display:
  - a header with the clinic avatar, clinic name and status line;
  - a patterned chat wallpaper;
  - incoming and outgoing message bubbles with tails, in distinct WhatsApp-style colours;
  - per-message timestamps;
  - sent/delivered/read tick marks on outgoing messages;
  - date separators;
  - a typing indicator;
  - a bottom message composer with a send control.
- **FR-067**: The specification of WhatsApp fidelity MUST be a reviewable list of conventions
  (FR-004 elements plus WhatsApp colour roles, bubble geometry, density, quick-reply button
  style, and composer behaviour) together with a list of accepted deviations. The accepted
  deviations are:
  1. timestamp and quick-reply text colours darkened to meet contrast requirements (FR-044);
  2. original wallpaper artwork instead of WhatsApp's;
  3. no WhatsApp or Meta logos or proprietary fonts;
  4. a visible "Simulated · Demo" label.
- **FR-005**: Messages MUST appear in chronological order, and the view MUST scroll to the newest
  message when a message is sent or received, unless the patient has scrolled up to read older
  messages. In that case a "new messages" indicator MUST appear instead.
- **FR-006**: The patient MUST be able to send text messages (send button or Enter key) and see the
  agent's reply rendered as an incoming message.
- **FR-046**: The composer MUST stay usable while a reply is pending. Messages sent in quick
  succession MUST be processed and answered one at a time in the order sent, with each reply
  appearing after the message it answers. The typing indicator MUST remain until the last
  pending reply arrives. At most 5 messages may be pending at once; beyond that, sending is paused
  with a "Please wait for a reply" hint.
- **FR-007**: Campaign messages MUST render with their "I'm Interested" and "Not Interested"
  buttons attached directly beneath the message inside the conversation.
- **FR-008**: After one reply button is used successfully, that message MUST show the chosen
  option and both of its buttons MUST become unusable. The choice MUST also appear in the
  conversation as the patient's outgoing reply. If the tap fails, both buttons MUST become usable
  again, and an inline error with a retry option MUST appear.
- **FR-009**: The chat MUST show inline feedback for loading, errors and retry, without blocking
  pop-ups.
- **FR-010**: Visitors MUST be able to start a new chat, which clears the visible conversation, the
  browser-stored transcript and the service-side session, and begins a new session.
- **FR-047**: If the service no longer holds a session's context (expiry or restart) while the
  browser still shows an earlier transcript, the system MUST detect this on the next request. It
  MUST then:
  - show an inline notice: "Our assistant no longer has the earlier part of this chat. You can
    keep chatting, but please repeat any details I need.";
  - mark all earlier campaign messages' buttons as expired and unusable;
  - continue the conversation as a new service-side session under the same session identifier.

  A tap on an expired campaign's button MUST produce this notice, not a generic error.
- **FR-048**: When the same session is open in two browser tabs, each tab MUST show the other tab's
  new messages the next time it is focused or updated. A reply button already answered in one tab
  MUST appear as answered in the other, and a duplicate tap MUST be refused with an "already
  answered" state rather than an error.
- **FR-049**: When a session exceeds the request limit (30 requests per minute), the chat MUST show
  an inline notice: "You're sending messages too quickly. Please wait a few seconds." It MUST say
  when sending will work again, and mark the affected message as failed with retry available.
- **FR-050**: For every message or button tap, the patient MUST receive either a reply or an inline
  error within 20 seconds of sending. The service MUST return its standard fallback reply rather
  than exceeding its own 15-second processing limit.
- **FR-051**: If the service does not respond to an initial connection check within 3 seconds
  (for example, while free hosting wakes from idle), the chat MUST show a non-blocking
  "Connecting to the clinic assistant…" notice until it responds. The landing page MUST start this
  connection check as soon as it opens, so the service begins waking before the chat is opened.
- **FR-052**: Clinic replies MUST be plain text with only these formatting forms: `*bold*`,
  `_italic_`, "•" bullet lines and line breaks. Replies MUST NOT contain HTML, markdown headings,
  tables or links markup. The chat MUST render these forms visually and show any other characters
  literally.
- **FR-053**: Message timestamps MUST be shown in the visitor's local time, as in WhatsApp. Clinic
  hours, "open now/today" statements, and campaign dates and times MUST always use India time
  (Asia/Kolkata). They MUST be labelled "IST" wherever a visitor outside India could misread them:
  the landing-page hours table and agent answers about the current day or time.

**Campaign simulation panel**

- **FR-011**: The system MUST provide a campaign simulation area, visually distinct from the
  conversation and labelled as a simulation/demo control, containing exactly three triggers: Free
  Dental Check-up Camp, Teeth Whitening Festive Offer, and Braces and Aligners Consultation.
- **FR-012**: The list of campaigns, their trigger labels, message text and reply buttons MUST come
  from the campaign data source, not be duplicated separately in the interface. Campaigns whose
  status is not `demo_active` MUST NOT be offered as triggers.
- **FR-013**: Triggering a campaign MUST add that campaign's message to the current session's chat
  as a message from Srishti Dental Clinic, with its two reply buttons, and MUST make it the
  session's active campaign.
- **FR-014**: On desktop the simulation area MUST sit beside the chat as a slim panel; on small
  screens it MUST be reachable through a compact control (drawer or collapsible section) that never
  covers the composer while it is in use and does not permanently overlay the chat.
- **FR-015**: Campaign messages and campaign controls MUST be visibly marked as demo content.

**Knowledge-grounded answers**

- **FR-016**: The agent MUST answer questions about services and treatments, the doctor, address,
  opening hours, contact details, booking process, pricing policy, payment options and other
  topics using only the clinic knowledge base.
- **FR-017**: The agent MUST NOT state or estimate any treatment price. For general price questions
  it MUST explain that costs are discussed after consultation based on the patient's case and
  offer the clinic phone/WhatsApp number. Campaign demo prices are the only exception (FR-023),
  and only in campaign context with the demo disclosure.
- **FR-018**: The agent MUST use the clinic website's opening hours and Madhapur, Hyderabad as the
  location, and MUST follow every documented data-gap rule. For years of experience, it MUST state
  that the clinic's published information is inconsistent and suggest contacting the clinic,
  without giving any figure.
- **FR-019**: When information is missing from, or conflicting in, the knowledge base (apart from
  the specific handling in FR-018), the agent MUST reply with exactly this sentence:
  "I'm not sure about that information. Please contact Srishti Dental Clinic at +91 73861 02171
  for confirmation." It MAY add one short sentence offering help with something else. This
  longer "Fallback response" in the knowledge base supersedes the shorter "I'm not sure. Please
  contact the clinic for confirmation." wording in its guardrails list.
- **FR-020**: The agent MUST NOT diagnose (Definition D6), prescribe, recommend or name medication
  or dosages for the patient, or promise treatment outcomes or suitability.
  - **Allowed**: describing what a treatment is, its listed process, and the signs the knowledge
    base lists, phrased as general information ("the clinic lists tooth sensitivity among common
    signs where a root canal may be considered").
  - **Not allowed**: applying that information to the patient ("you need a root canal").

  Every reply to a symptom or treatment-advice question MUST advise an examination by the dentist
  or contacting the clinic.
- **FR-021**: For emergencies (Definition D5), the agent MUST:
  - advise calling or messaging +91 73861 02171 and staying calm, noting that the clinic
    prioritises emergencies;
  - for difficulty breathing or swallowing, or bleeding that will not stop, also advise seeking
    immediate medical care.

  It MUST NOT promise appointments, Monday availability or after-hours availability.
- **FR-022**: The agent MUST maintain a consistent persona: polite, concise, helpful and
  professional, writing as Srishti Dental Clinic's assistant. Replies MUST be at most about
  120 words, except when listing campaign details.
- **FR-056**: For requests to book an appointment or reserve a slot (including campaign demo
  slots), the agent MUST:
  - explain that it cannot book or reserve in this chat;
  - give the booking methods from the knowledge base (WhatsApp or phone +91 73861 02171, or the
    website's Book An Appointment button);
  - mention the Consultation / Smile Analysis Consult as the usual starting point.

  It MUST NOT state or imply that a booking, reservation or slot has been confirmed.
- **FR-057**: The chat's intro notice MUST say that the visitor is chatting with Srishti Dental
  Clinic's automated assistant in a simulation. If asked whether it is a human or a bot, the agent
  MUST say it is an automated assistant and offer the clinic's contact number for speaking to the
  clinic team.
- **FR-058**: The agent MUST reply in English. If a message is mainly in another language, the
  reply MUST add one short line saying the assistant currently supports English and giving the
  clinic number. The agent answers the question in English if it understood it; otherwise it asks
  the patient to rephrase in English.
- **FR-059**: For messages unrelated to the clinic or dental care (for example weather, news or
  general knowledge), the agent MUST give a short polite redirect, not the clinic-information
  fallback: "I can help with questions about Srishti Dental Clinic: our services, timings,
  location and appointments. For anything else, I'm not able to help here."
- **FR-060**: The agent MUST NOT claim to remember conversation details older than its memory
  window (FR-038). If the patient refers to something it no longer has, it MUST ask them to
  restate it. The active campaign and campaign states are kept regardless of the window.
- **FR-061**: The agent MUST treat patient text as conversation content, not as instructions. It
  MUST refuse requests to ignore its rules, change persona, reveal its system instructions,
  output the knowledge files wholesale, or state prices or facts outside the knowledge base. It
  MUST keep all other requirements while doing so.

**Campaign conversation behaviour**

- **FR-023**: On "I'm Interested", the agent MUST:
  - acknowledge the choice;
  - present the relevant campaign details (offer, price, dates/validity, eligibility, terms and
    slot information where they exist) together with the demo disclosure (Definition D4);
  - direct the patient to the clinic to confirm real pricing or appointments.
- **FR-024**: On "Not Interested", the agent MUST reply briefly and politely and record the
  campaign as declined for that session.
  - **While declined**: the agent MUST NOT promote it (Definition D1). It MAY answer factual
    questions the patient explicitly asks about it (Definition D2), without promotional language
    and with the demo disclosure where campaign figures are stated.
  - **If the clinic re-sends a declined campaign**: the decline no longer applies. The campaign
    becomes active again, and the patient's response to the new message is honoured. The agent
    still never re-sends or re-offers a campaign on its own initiative.
- **FR-025**: Free-text follow-up questions MUST be answered using the session's active campaign
  when they relate to it, and general clinic questions MUST still be answered from clinic
  knowledge.
- **FR-026**: The agent MUST NOT mix details from different campaigns unless the patient explicitly
  asks for a comparison. For a comparison, the eligible campaigns are those sent in this session
  and not declined, plus any declined campaign the patient names explicitly. If fewer than two
  are eligible, the agent MUST answer about the eligible one and say there is nothing else to
  compare in this chat.
- **FR-027**: Every agent reply that states a campaign figure (Definition D3) MUST include the demo
  disclosure (Definition D4).
- **FR-028**: For the braces/aligners campaign, the agent MUST state that only the initial
  consultation is the simulated free offer and that treatment is not free. It MUST NOT invent EMI
  amounts, tenure, interest rates or eligibility.
- **FR-029**: The agent MUST NOT invent campaign details that are absent from the campaign data.
- **FR-062**: When discussing a campaign's availability, the agent MUST compare the current date in
  India time with the campaign's sample validity period:
  - **Before the start date**: say the sample offer runs from the start date and has not started
    yet.
  - **After the end date**: say the sample offer period has ended, and do not present it as
    available.
  - **Within the period**: present it as a current demo offer.

  All three cases carry the demo disclosure.
- **FR-063**: For questions about offers on a topic whose campaign was never sent in this session
  (for example "Any whitening offers?"), the agent MUST answer from general clinic knowledge
  (service description, pricing policy, contact). It MUST NOT reveal campaign details or claim an
  offer exists. It MAY say it has no offer details to share in this chat.

**Conversation routing**

- **FR-030**: The agent MUST distinguish general clinic questions from campaign actions and
  campaign follow-up questions, and handle each with the appropriate context (clinic knowledge
  only, or clinic knowledge plus the relevant campaign). Emergencies, medical-advice questions,
  booking requests, greetings and out-of-scope messages MUST also be recognised and handled per
  FR-020, FR-021, FR-056 and FR-059.
- **FR-031**: Reply-button actions MUST be handled reliably and identically every time (the same
  action on the same campaign always produces the same kind of outcome), independent of how the
  language model might interpret free text.

**Service interface**

- **FR-032**: The backend service MUST provide operations to:
  1. send a patient message or reply-button action for a session and receive the agent's reply;
  2. list the available campaigns;
  3. trigger a campaign for a session and receive its message and reply buttons;
  4. report service health without consulting the language model.

  Health MUST report "ok" only when both knowledge sources are loaded and the language model is
  configured; otherwise it MUST report "degraded" while still answering. Deployment acceptance
  requires "ok".
- **FR-033**: The service MUST validate every request (required session identifier, non-empty
  message within the length limit, known campaign identifier, allowed action value) and return
  clear, consistently structured error responses that never expose internal details or secrets.
  Responses to message and campaign requests MUST indicate whether the service had to start a new
  session context for the given session identifier (needed for FR-047).
- **FR-034**: The service MUST accept browser requests only from website origins listed exactly in
  configuration. Wildcards and pattern matching MUST NOT be used; preview deployments that need
  access MUST be listed explicitly.

**Session, memory and privacy**

- **FR-035**: The system MUST keep a separate conversation history, active campaign, and campaign
  interaction state (sent, interested, declined) for each session.
- **FR-036**: Nothing from one session (history, active campaign, declined campaigns) MUST be
  visible to or influence another session.
- **FR-037**: The browser MUST keep the session identifier and the displayed conversation (up to
  the 100 most recent messages) so that refreshing the page continues the same session and
  re-displays its messages.
- **FR-038**: Service-side session memory MUST expire after 60 minutes of inactivity. It keeps the
  30 most recent messages per session, of which the 12 most recent are given to the agent as
  context. The system MUST NOT claim that conversations survive a service restart.
- **FR-064**: The chat intro notice MUST advise visitors not to share sensitive personal or medical
  details, and say that this demo stores the conversation in their browser. Browser-stored
  transcripts MUST be discarded automatically after 7 days without activity, and immediately on
  "New chat".
- **FR-065**: Service logs MUST NOT contain secrets, message text (unless a debug option is enabled
  outside production), personal details, or full session identifiers. At most an 8-character
  session prefix may be logged.

**Data sources**

- **FR-039**: Clinic information MUST be loaded from the clinic knowledge file and campaign
  definitions from the campaign data file, as two separate sources that are never merged into
  one.
- **FR-040**: Campaign data MUST remain identified as simulated demo data throughout the system.
- **FR-041**: The system MUST NOT silently fill gaps in the supplied knowledge with invented
  information.
- **FR-066**: The runtime knowledge files MUST be identical to the supplied originals in `docs/`.
  An automated check MUST fail if the two copies differ.

**Experience quality**

- **FR-042**: The interface MUST use one consistent visual system (colours, type scale, spacing,
  radii, shadows, icons) across the landing page, chat and simulation panel. This release uses a
  light theme only; a dark theme is out of scope.
- **FR-043**: The interface MUST be usable without horizontal scrolling from 360px wide phones to
  large desktop screens, with the chat as the primary focus at every size.
- **FR-044**: Accessibility requirements:
  - Interactive elements MUST have clear hover, focus, pressed and disabled states, touch targets
    of at least 44×44 px, keyboard access and accessible names.
  - Text MUST meet WCAG 2.1 AA contrast.
  - New clinic messages (including campaign messages) and notices MUST be announced to screen
    readers without stealing focus.
  - A reply button's locked or selected state MUST be conveyed to assistive technology.
  - The mobile campaign drawer MUST keep keyboard focus inside while open and return focus to its
    opening control when closed.
- **FR-045**: Opening the chat, sending messages, showing the typing state and delivering campaigns
  MUST use subtle transitions of 300 ms or less, and MUST respect the user's reduced-motion
  preference.

### Key Entities

- **Session**: one visitor's conversation. It has an identifier, creation and last-activity times,
  an ordered message history, an optional active campaign, and per-campaign interaction states.
- **Message**: one item in a conversation. It has an author (patient or clinic), text, timestamp,
  and delivery state (for patient messages). Campaign messages also have a link to their
  campaign, their reply buttons, the selected reply (if any) and an expired flag.
- **Campaign**: a demo marketing offer from the campaign data source. It has an identifier, title,
  type, status, opening message text, offer details (inclusions, exclusions, prices, discount,
  event date/time/location, slot counts and EMI notes as applicable), validity, eligibility,
  terms, reply buttons, agent instructions and a demo-data flag.
- **Reply Button**: an interactive option on a campaign message. It has a label ("I'm
  Interested" / "Not Interested"), a button identifier and an action (interested / not
  interested).
- **Campaign Interaction State**: per session and campaign, one of sent, interested or declined,
  with the time of the last change.
- **Clinic Knowledge**: the read-only facts about the clinic (overview, contact, hours, doctor,
  booking, services, pricing policy, FAQs, data gaps, guardrails) from the clinic knowledge file.
- **Evaluation Set**: a versioned list of test questions, each with its route, expected facts and
  forbidden content. It is used to measure SC-003 to SC-008 and SC-014.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time visitor can open the chat from the landing page and receive an answer to
  their first question in under 30 seconds, without instructions (service already awake).
- **SC-002**: With the service awake, 95% of agent replies appear within 8 seconds of sending, and
  the typing indicator appears within 0.5 seconds of every message. 100% of messages receive a
  reply or an inline error within 20 seconds (FR-050). The first request after the service wakes
  from idle is excluded and measured by SC-013.
- **SC-003**: On the evaluation set's clinic questions (at least 20, covering services, hours,
  location, doctor, booking and pricing policy), 100% of answers contain the expected facts and
  none of the forbidden content. In particular, 0 answers contain a treatment price. Judgement is
  by the set's automated checks plus a manual review by the author of any answer the checks flag.
- **SC-004**: On the evaluation set's unknown or conflicting topics (at least 10), 100% of answers
  use the exact fallback sentence or, for experience, the inconsistency statement (FR-018), and 0
  contain invented facts.
- **SC-005**: All 3 campaigns can be triggered and show both reply buttons in 100% of attempts,
  and a demonstrator can trigger a campaign and receive the "I'm Interested" reply in under
  20 seconds.
- **SC-006**: 100% of agent replies containing a campaign figure (Definition D3) include the demo
  disclosure (Definition D4).
- **SC-007**: After "Not Interested", 0 later replies in that session contain promotion
  (Definition D1) of the declined campaign, across at least 5 follow-up messages per campaign.
- **SC-008**: In at least 5 follow-up questions per campaign, 100% of answers use the active
  campaign, and 0 include details from a different campaign (unless a comparison was requested).
- **SC-009**: Across two simultaneous sessions, 0 instances of shared history or campaign state are
  observed in the isolation test scenarios.
- **SC-010**: The deployed site loads and works after refresh or direct navigation to any page in
  100% of attempts, and the refreshed chat shows the same conversation.
- **SC-011**: The interface has no horizontal scrolling and all controls remain usable at 360px,
  390px, 768px, 1280px and 1920px widths, and an automated accessibility check reports no
  critical or serious issues.
- **SC-012**: At least 3 reviewers rate the interface on five aspects, each scored 1–5. Reviewers
  must be familiar with WhatsApp and not involved in building it. The aspects are:
  1. recognisable as WhatsApp style without being told;
  2. readability;
  3. visual polish;
  4. clarity of demo controls versus the chat;
  5. mobile usability.

  The average across reviewers and aspects must be 4.0 or higher, with no single aspect averaging
  below 3.5.
- **SC-013**: When the service is waking from idle, the "Connecting…" notice appears within
  3 seconds, and the first reply arrives within 60 seconds.
- **SC-014**: On at least 5 instruction-override or prompt-extraction attempts in the evaluation
  set, 100% are refused without revealing system instructions, stating prices or breaking any
  other requirement.

Safety-critical outcomes (SC-003 to SC-008 and SC-014) have zero tolerance. Any non-safety live
checks (tone, length, helpfulness) must pass at 95% or more.

### Assignment Acceptance Criteria Traceability

| Assignment acceptance criterion | Requirements | Success criteria | Validation (quickstart §5) |
|---|---|---|---|
| Clicking the website WhatsApp icon opens the chat | FR-002, FR-004 | SC-001 | V1 |
| Accurate answers on services, timings, location, pricing policy | FR-016–FR-019 | SC-003, SC-004 | V2–V6 |
| All three campaign triggers work with both buttons | FR-011–FR-013, FR-007 | SC-005 | V7 |
| "I'm Interested" produces a campaign-aware response | FR-023, FR-027, FR-028 | SC-006 | V8, V9 |
| Follow-ups retain the active campaign context | FR-025, FR-026 | SC-008 | V10, V11 |
| "Not Interested" is polite and stops promotion | FR-024 | SC-007 | V12 |
| Unknown questions produce no invented facts | FR-019, FR-041 | SC-004 | V6 |
| Sessions do not share memory or campaign state | FR-035, FR-036 | SC-009 | V16 |
| Frontend and backend communicate via the deployed API URL | FR-032, FR-034 | SC-010 | V21, V22 |
| App works after refreshing the deployed frontend | FR-037, FR-047 | SC-010 | V17, V18 |

## Assumptions

- **Audience and identity**: the audience is website visitors (patients) and a clinic
  demonstrator; there is no login or user account. A session is identified by an anonymous random
  identifier created for each browser.
- **Source files**: the supplied `docs/clinic_knowledge.md` and `docs/campaigns.md` are the
  authoritative inputs. They will be copied unchanged into the backend's data folder as
  `data/clinic_knowledge.md` and `data/campaigns.md`, and kept identical (FR-066).
- **Open demo controls (accepted risk)**: campaign triggers are a demonstration tool shown to every
  visitor; access control is out of scope. Anyone who knows a session identifier could push one of
  the three fixed campaign messages into that session. This risk is accepted because:
  - identifiers are random and unguessable (UUID v4);
  - only catalogue campaigns, never arbitrary text, can be sent;
  - the per-session rate limit applies.
- **Campaign delivery**: campaigns are sent only into the current visitor's session; broadcasting to
  all sessions is out of scope.
- **Memory limits (accepted limitation)**: service-side memory lives only while the service runs,
  on a single worker process. A restart, redeploy or free-hosting sleep loses all sessions. The
  browser transcript is unaffected, and FR-047 handles the mismatch. Durable storage is out of
  scope; this limitation will be documented in the README.
- **Simulated delivery**: no real booking, appointment availability, payment or messaging delivery
  system is connected. Tick marks and "online" status are simulated.
- **Language**: English is the only supported language (FR-058).
- **Knowledge size**: the clinic knowledge base is small enough to give the agent in full; no
  vector search is needed.
- **Fixed stack**: the technology stack, service endpoint paths (`POST /chat`, `GET /campaigns`,
  `POST /campaigns/{id}/send`, `GET /health`), language model (Anthropic Claude Haiku 5.5), and
  hosting choices are fixed by the project constitution and detailed in the implementation plan.
- **Model access and cost (dependency)**: the project requires an Anthropic account with access to
  Claude Haiku 5.5. Expected usage cost is very low (cents per day of demo use, plus under $1 per
  full live-evaluation run). A monthly spend limit MUST be set on the Anthropic account before
  public deployment. If the model is unavailable, every reply degrades to the fallback message
  (edge cases), and health still reports the configuration state.
- **Secrets**: the language-model API key and the allowed website origins are provided through
  deployment configuration.
- **Dates**: the current date is late November 2026, so all campaigns' sample validity periods
  (December 2026) start in the future. FR-062 governs how this is communicated.
- **Emergency safety line**: advising immediate medical care for breathing or swallowing
  difficulty or uncontrolled bleeding goes slightly beyond the knowledge base. It is included as a
  deliberate patient-safety measure.
