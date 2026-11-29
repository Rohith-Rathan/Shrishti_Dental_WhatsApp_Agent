# Srishti Dental Clinic. Campaign Knowledge Base

> **Data status:** DEMO_ONLY_NOT_VERIFIED  
> **Purpose:** Simulated campaign data for the Srishti Dental Clinic WhatsApp Agent assignment.  
> **Currency:** INR  
> **Timezone:** Asia/Kolkata

> **Important:** All campaign dates, discounts, promotional prices, slot counts, availability, and campaign terms in this file are fictional sample data created for the assignment. They are not confirmed offers from Srishti Dental Clinic and must not be represented as real-world offers.

## Campaign 1. Free Dental Check-up Camp

- **Campaign ID:** `free-dental-checkup-camp`
- **Type:** event
- **Status:** demo_active

Srishti Dental Clinic is hosting a Free Dental Check-up Camp. Would you like to know more or reserve a sample demo slot?

### Offer and campaign details

**Offer:**
- **Title:** Free dental check-up
- **Description:** A basic dental check-up at no charge as part of this simulated campaign.
- **Included:**
  - Initial dental consultation
  - Basic examination of teeth and gums
  - General oral-hygiene guidance
- **Excluded or not confirmed:**
  - X-rays
  - Medicines
  - Cleaning or other procedures
  - Any treatment identified during the check-up

**Event:**
- **Date:** 2026-12-12
- **Display date:** 12 December 2026
- **Start time:** 10:00
- **End time:** 16:00
- **Location:** Srishti Dental Clinic, 1st Floor, K.R.B. House, H. No. 1-65/29, Road No. 9, Kakatiya Hills, Madhapur, Hyderabad - 500 081
- **Demo total slots:** 20
- **Demo slots remaining:** 12
- **Slot note:** Sample values only. No live booking or availability system is connected.

### Validity

- **Start date:** 2026-12-01
- **End date:** 2026-12-12

### Eligibility

- Sample campaign intended for people interested in an initial dental check-up.
- Appointment confirmation is required.

### Terms

- This is a fictional campaign for demonstration.
- The sample offer covers only the inclusions listed above.
- Additional tests or treatment, if recommended, are not included in the free check-up.
- The sample slot count is not live availability.

### Interactive buttons

- **I'm Interested** (`interested`). Action: `campaign_interested`
- **Not Interested** (`not_interested`). Action: `campaign_not_interested`

### Agent instructions

- **Interested:** Acknowledge interest, explain the sample date, location, inclusions and demo slot information. Clearly state that slots are illustrative and ask the user to contact the clinic to confirm a real appointment.
- **Not interested:** Respond briefly and politely. Do not continue promoting this campaign.
- **Follow-up context:** Use this campaign's event and offer details for subsequent questions in this conversation.

## Campaign 2. Teeth Whitening Festive Offer

- **Campaign ID:** `teeth-whitening-festive-offer`
- **Type:** discount_offer
- **Status:** demo_active

Get ready for a brighter smile with our simulated Teeth Whitening Festive Offer. Would you like to see the offer details?

### Offer and campaign details

**Offer:**
- **Service:** Teeth Whitening
- **Discount percentage:** 25
- **Sample regular price:** 4000
- **Sample offer price:** 3000
- **Currency:** INR
- **Price label:** Fictional demo price
- **Price note:** These prices and discount are invented for the assignment and are not clinic-approved prices.
- **Treatment options from knowledge base:**
  - In-office teeth whitening
  - Take-home whitening kit
- **Eligibility:**
  - Subject to dental assessment and suitability confirmed by the treating dentist.
  - The exact treatment option must be confirmed during consultation.

### Validity

- **Start date:** 2026-12-01
- **End date:** 2026-12-31
- **Display text:** 1 December 2026 to 31 December 2026

### Terms

- This is a fictional campaign for demonstration only.
- The sample offer price is not a published Srishti Dental Clinic price.
- Final treatment suitability and plan require consultation.
- The sample discount cannot be assumed to apply to other services.
- Do not promise results or treatment suitability.

### Interactive buttons

- **I'm Interested** (`interested`). Action: `campaign_interested`
- **Not Interested** (`not_interested`). Action: `campaign_not_interested`

### Agent instructions

- **Interested:** Acknowledge interest and answer questions using this campaign's fictional demo discount, sample price, validity and terms. Clearly disclose that the offer is simulated and not a confirmed clinic offer. Guide the user to contact the clinic for actual pricing and booking.
- **Not interested:** Respond briefly and politely. Do not continue promoting this campaign.
- **Follow-up context:** Use this campaign's details for subsequent questions. Do not substitute the clinic's general pricing policy for the campaign context, but disclose that the sample campaign price is fictional.

## Campaign 3. Braces and Aligners Consultation

- **Campaign ID:** `braces-aligners-consultation`
- **Type:** consultation_offer
- **Status:** demo_active

Thinking about straighter teeth? Explore a free braces and aligners consultation with Dr. A. Manasa as part of this simulated campaign.

### Offer and campaign details

**Offer:**
- **Title:** Free initial consultation
- **Services:**
  - Braces
  - Invisalign / Invisible Braces
- **Doctor:** Dr. A. Manasa
- **Doctor source status:** Doctor name is from the supplied clinic knowledge base.
- **Emi options:**
  - **Mentioned:** True
  - **Description:** EMI or financing options may be discussed during consultation.
  - **Specific terms:** Not specified.
  - **Note:** The assignment asks for EMI options. The clinic knowledge base mentions flexible payment and financing plans, including Invisalign, but does not publish EMI amounts, tenure, interest rates or eligibility. Do not invent those details.

### Validity

- **Start date:** 2026-12-01
- **End date:** 2026-12-31
- **Display text:** 1 December 2026 to 31 December 2026

### Eligibility

- For people interested in discussing braces or clear aligner treatment.
- Treatment suitability is determined after consultation.

### Terms

- This is a fictional campaign for demonstration only.
- The free consultation does not mean the treatment itself is free.
- Treatment cost is determined after consultation based on the patient's case.
- EMI availability, eligibility and terms must be confirmed directly with the clinic.

### Interactive buttons

- **I'm Interested** (`interested`). Action: `campaign_interested`
- **Not Interested** (`not_interested`). Action: `campaign_not_interested`

### Agent instructions

- **Interested:** Explain that the sample campaign offers a free initial consultation with Dr. A. Manasa to discuss braces or Invisalign. Clarify that treatment is not free. Explain that EMI or financing can be discussed, but exact terms are not available. Offer the clinic's contact details for confirmation.
- **Not interested:** Respond briefly and politely. Do not continue promoting this campaign.
- **Follow-up context:** Use this campaign's consultation and payment context for subsequent questions.

## Shared Agent Rules

- The campaign selected or sent most recently should be stored as the active campaign in the conversation session.
- Free-text follow-up questions should be answered using the active campaign context.
- Do not mix details from different campaigns unless the user explicitly asks to compare them.
- When the user selects I'm Interested, acknowledge the selection and answer relevant campaign questions.
- When the user selects Not Interested, respond politely and stop promoting that campaign.
- Do not invent campaign details that are absent from the campaign record.
- All campaign records in this file are simulated assignment data, not verified real clinic offers.
- For real appointment confirmation, direct users to WhatsApp or phone at +91 73861 02171.
