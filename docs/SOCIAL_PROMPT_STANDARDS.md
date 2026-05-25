# Social Prompt Standards

This document records the reusable prompt, copy, QA, and delivery standards for future image, video, copy, Social Pack Generator, DCimage Bot, and Hermes image/render-agent work.

## Brand-neutral and industry-agnostic

These standards are deliberately generalized for outward-facing, multi-industry use. Client names, destination names, industry-specific objects, and platform account labels must be injected as campaign data, not hard-coded into templates or prompts.

Use placeholders such as:

```text
[BRAND]
[INDUSTRY]
[CAMPAIGN]
[SUBJECT]
[AUDIENCE]
[OFFER]
[CTA]
[PLATFORM]
[CANVAS]
[REGION_OR_MARKET]
[PRIMARY_VISUAL_ANCHORS]
```

The default product promise is:

```text
campaign brief -> platform-native visual plan -> image/video prompt pack -> copy -> QA -> manifest/checksums -> human handoff
```

## Multi-industry visual prompt template

Use this as the base prompt for any premium visual asset. Replace the bracketed fields with campaign data.

```text
Create a warm, premium, hand-crafted editorial illustration or scene for [BRAND] in the [INDUSTRY] industry, designed for [PLATFORM]. The image should feel like a high-quality magazine spread mixed with a personal field notebook or product storybook: tactile media texture, visible paper/material grain when appropriate, warm natural light, layered foreground / midground / background, small human or object interactions that feel natural, subject-specific anchors, and subtle planning or usage objects related to [SUBJECT].

Mood: [MOOD_KEYWORDS]. Useful, calm, credible, not overly commercial, not a loud ad, not a generic template.

The scene should communicate [CAMPAIGN_VALUE]: [VALUE_EXPLANATION]. Leave natural negative space for overlay text, especially [SAFE_AREA_HINT].
```

## Reference-grade artwork standard

Use when generating new background or hero assets:

```text
Reference-grade hand-crafted illustration matching the approved campaign art standard for [BRAND] / [INDUSTRY]: visible physical texture across the whole image, layered media such as watercolor / gouache / pencil / ink / collage / photography-informed paint as appropriate, dense but warm story details, strong foreground / midground / background depth, natural small human or object interactions, subject-specific anchor details, no readable typography unless exact text is explicitly requested, no poster border.

Rich texture and high detail density; full tonal range with warm highlights and deep shadow accents; varied pigments/materials; foreground texture; atmospheric but not pale; never flat vector art.
```

## Negative Prompt / 禁止項

Start with this universal negative prompt and add industry-specific exclusions:

```text
no vector icon, no flat geometric illustration, no simplified template card, no reused composition, no generic background, no large flat color blocks, no unapproved logo, no UI mockup unless requested, no poster border, no readable text unless exact text is requested, no gibberish lettering, no 3D render unless requested, no corporate stock illustration, no short-video-style oversized caption card, no white boxed text blocking the artwork, no SVG-like shapes, no abstract template pattern, no fake brand marks, no unsafe or misleading scene details
```


## Product / SKU consistency gate

Use this gate for food, beverage, retail, ecommerce, packaging, menu-item, merchandise, or any campaign where the asset represents a specific product/SKU rather than a loose scene or mood.

Final product/SKU outputs must use a **same-source or reference-locked master product image**. Platform variants may adapt framing, safe-area placement, and text overlay, but they must preserve the product identity:

```text
same product/SKU across platforms
same ingredient, topping, decoration, shape, and packaging identity
same visible filling/layer structure when the product cross-section is part of the sellable item
same count of defining decorations or markers when specified by the campaign
```

Failure examples:

```text
one platform shows strawberry filling while another shows only cream
one platform changes the topping count or garnish placement
one platform turns a slice into a different whole product
one platform crops the product so only secondary props remain
```

For product/SKU campaigns, do **not** independently generate per-platform product variants that change SKU identity. Prefer:

```text
approved master product image -> platform adaptation/crop/layout
reference-locked edit/outpaint -> preserve the product, extend only environment
```

## Subject-first platform adaptation

Correct dimensions are not enough. A platform adaptation fails if the visual keeps only secondary props, sky, wall, head tops, or empty space while losing the intended subject.

Final/premium assets should be platform-native and subject-first:

```text
landscape platforms: keep the subject complete and dominant in a natural landscape composition
vertical platforms: keep the subject complete; shrink the subject if needed before cropping it incomplete
Story / vertical product canvases may shrink the product to keep it complete
scenario campaigns: platform-native scenario generation is acceptable for non-SKU campaigns when people/activity/context stay on brief
```

## Blur padding is fallback/draft only

Blur padding is fallback/draft only. It can be used to quickly review a subject without cropping it, but final-quality assets should not rely on visible blurred side/top/bottom bands, border extension artifacts, or a small foreground image pasted onto a blurred background.

Final outputs should prefer:

```text
platform-native target-ratio generation
same-source/reference-locked product adaptation
true subject-aware crop windows
```

## Platform canvas recipes

### X / Twitter thread card

Target:

```text
1600×900 PNG, 16:9 landscape
```

Prompt:

```text
Design a 16:9 X / Twitter thread card for [BRAND]. The layout should feel like an editorial card for [INDUSTRY], not a repost from another platform and not a hard advertisement.

Composition:
- Left 35–45%: clean editorial text area with warm paper-like or brand-appropriate gradient.
- Right 55–65%: high-quality hand-crafted illustration or campaign artwork, fully visible and immersive.
- Use no-frame layout unless the brand system explicitly requires a frame.
- Avoid white boxed caption panels that block the artwork.
- Add subtle text shadow or pale outline for readability.
- Keep the artwork as the main visual subject.
- Include a small [BRAND] mark or campaign identifier only if approved.
- Include a small tag such as [SAVE_TAG], [TIME_TAG], [VALUE_TAG], or [REPLY_CTA].

Tone:
- Editorial, useful, calm, credible, saveable.
- Not too salesy.
```

Example text structure:

```text
Kicker: [CAMPAIGN / MARKET]
Headline: [ONE_CLEAR_PROMISE]
Body: [ONE_SENTENCE_VALUE]
Tag: [SAVE_OR_REPLY_CTA]
```

### Instagram carousel card

Target:

```text
1080×1350 PNG, 4:5 portrait
```

Prompt:

```text
Design an Instagram 4:5 carousel card for [BRAND], optimized as a saveable guide for [AUDIENCE]. The card should feel like one page from a warm illustrated magazine, guidebook, notebook, catalog, or field guide appropriate to [INDUSTRY].

Composition:
- Full-bleed hand-crafted artwork as background.
- No white frame and no heavy caption box unless required by brand guidelines.
- Use subtle gradient overlays for text readability.
- Put the key headline in a natural negative-space area.
- Keep one main message per card.
- Add a small bottom brand mark: [BRAND] · [CAMPAIGN_OR_CATEGORY].
- Add a small meta tag: [SAVE_PROMPT] / [VALUE_PROMPT] / [MOOD_PROMPT].

Visual tone:
- warm, editorial, useful, calm, premium but approachable.
- saveable guide, not a discount ad.
- enough artwork exposure so the illustration still carries emotion.
```

Example text structure:

```text
Kicker: [CAMPAIGN]
Headline: [PRIMARY_MESSAGE]
Body: [SUPPORTING_VALUE]
Meta: [SAVE_OR_ACTION_PROMPT]
```

### Story / Reels / Shorts teaser

Target:

```text
1080×1920 MP4, 9:16, 8–12 seconds, H.264, optional AAC ambient music
```

Prompt:

```text
Create a 9:16 Story / Reels / Shorts teaser for [BRAND] using hand-crafted campaign artwork. The video should feel like a calm visual teaser for [CAMPAIGN_VALUE], not a fast slideshow or loud ad.

Motion / visual direction:
- Slow zoom, gentle still-frame sequencing, or restrained parallax.
- Warm gradient overlay at the bottom for readability.
- Use large but minimal text: one short headline per frame.
- Keep artwork clean and immersive.
- CTA appears as a small pill: [CTA].
- Optional soft ambient music, low volume, licensed/generated only.

Frame structure:
1. Hook
2. Value idea 1
3. Value idea 2
4. Emotional or practical proof
5. CTA
```

## Copy generation prompts

### Thread copy

```text
Write a five-part thread for [BRAND] targeting [AUDIENCE]. The topic is [CAMPAIGN] for [SUBJECT].

Tone: useful, warm, editorial/founder voice, not salesy, not generic.

Structure:
1. Hook: frame the problem or aspiration.
2. Problem: explain why the usual approach wastes attention, time, money, or trust.
3. Value idea 01: specific actionable idea with vibe/timing/context.
4. Value idea 02: another option with audience fit.
5. CTA: [BRAND] helps turn [INPUTS] into [OUTCOME].

Keep each post concise. Include [attach: platform/path/card-XX.png] placeholders.
CTA options: Reply [KEYWORD], DM [DETAIL], Save this thread, Book a call, Start a draft.
```

### Caption copy

```text
Write an Instagram caption for [BRAND] targeting [AUDIENCE].

Topic: [CAMPAIGN] / [SUBJECT].

Tone: warm, useful, saveable, editorial, not too salesy.

Structure:
- Opening: identify the common weak approach.
- Value: explain the better way.
- Save CTA: Save this post for [USE_CASE].
- Lead CTA: Comment [KEYWORD] or DM [DETAIL].
- Hashtags: 6–10 relevant tags for [INDUSTRY], [SUBJECT], [REGION_OR_MARKET], [CAMPAIGN], and [BRAND] if appropriate.
```

## Campaign brief expansion prompt

```text
Generate a multi-platform social campaign pack for [BRAND].

Inputs:
- Industry: [INDUSTRY]
- Subject: [SUBJECT]
- Audience: [AUDIENCE]
- Key anchors: [ANCHOR 1], [ANCHOR 2], [ANCHOR 3]
- Mood keywords: [MOOD 1], [MOOD 2], [MOOD 3]
- CTA: [CTA]
- Platforms: [PLATFORM LIST]

Output:
1. X / Twitter thread card plan: 5 cards, 1600×900.
2. Instagram carousel plan: 7 cards, 1080×1350.
3. Story / Reels / Shorts teaser plan: 5 frames, 1080×1920, 8–12 sec.
4. Copy: thread-copy.md and caption.md.
5. Visual notes: no-frame where appropriate, hand-crafted editorial, no oversized short-video caption cards.
```

## Visual QA prompt

```text
Please perform visual QA for this social platform pack.

Check:
- Is it suitable for [PLATFORM], not copied from the wrong platform style?
- Is the text readable at platform preview size?
- Is the artwork still visible and not blocked?
- Does it feel like a high-quality editorial / saveable guide / credible campaign asset for [INDUSTRY]?
- Is it too salesy, too cluttered, too generic, or visually misleading?
- Any tofu, garbled text, unsafe crop, fake marks, or unapproved logos?
- Does the visual match the prompt evidence: foreground, midground, background, must_show, must_avoid?

Return PASS / BORDERLINE / FAIL.
List exact cards or frames to fix.
```

## Platform dimensions and use cases

```text
X / Twitter thread card:
- 1600×900
- 16:9
- timeline preview and editorial thread cards

Instagram carousel:
- 1080×1350
- 4:5
- main feed format and saveable guide

Story / Reels / Shorts teaser:
- 1080×1920
- 9:16
- teaser only, not main content
- H.264 MP4, optional AAC music

LinkedIn document carousel:
- 1080×1350 or PDF slide equivalents
- professional guide, checklist, decision support

Pinterest pin:
- 1000×1500
- evergreen discovery and saveable guide

Facebook post:
- 1200×630
- link-preview-compatible campaign card
```

## Delivery rules

Discord delivery must attach MEDIA:/absolute/path for final review artifacts. Do not only paste machine-local paths.

Formal handoff should include:

1. PNG / MP4 / MD artifacts attached with `MEDIA:/absolute/path` when responding in Discord.
2. `manifest.json`.
3. `sha256.txt` or explicit SHA256 list.
4. Contact sheet or equivalent QA artifact.
5. Copy files such as `thread-copy.md`, `caption.md`, or `posting-order.md` when generated.
6. Non-actions recorded.

No automatic publishing by default. Platform API posting, scheduling, credentials, public deployment, ad buying, and production service changes require separate explicit approval gates.

## Industry starter examples

Use these as examples, not lock-ins. Keep the placeholders and replace the concrete anchors with campaign data.

| Industry preset | Example [SUBJECT] | Example [OFFER] | Example [CTA] | Visual anchors |
|---|---|---|---|---|
| `food_beverage` | seasonal menu launch | limited tasting set / reservation window | Book a table / Save this menu | plated hero dish, kitchen craft, local ingredients, warm table scene |
| `retail_ecommerce` | product drop | bundle, collection, pre-order, gift guide | Shop the drop / Join waitlist | product texture, packaging, usage context, detail macro |
| `education_courses` | course enrollment | cohort, workshop, downloadable guide | Enroll / Get the syllabus | instructor moment, learner notes, before/after skill path |
| `real_estate` | property showcase | open house, neighborhood guide, buyer brief | Book a viewing / Request brochure | natural light, floor plan hints, neighborhood lifestyle |
| `health_wellness` | service explainer | consultation, program, class pass | Book consult / Start assessment | calm space, practitioner trust, non-diagnostic wellness cues |
| `events_community` | event promotion | early-bird ticket, community meetup, festival guide | RSVP / Share with a friend | venue atmosphere, people gathering, schedule objects |
| `b2b_saas` | feature launch | demo, migration support, ROI checklist | Book a demo / Download checklist | workflow panels, team collaboration, product benefit metaphors |
| `local_services` | service explainer | quote, maintenance plan, booking slot | Request a quote / Schedule service | technician craft, before/after detail, local context |
| `creator_personal_brand` | newsletter or content series | membership, download, live session | Subscribe / Join the list | creator desk, voice/personality objects, audience proof |
| `nonprofit_public_sector` | awareness campaign | resource guide, volunteer drive, public notice | Learn more / Volunteer / Share | community impact, accessible information, dignity-first scenes |

## Prompt evidence packet

For any generated or approved artwork used in a pack, store a machine-readable evidence file near the asset when practical. Local pack generation should also write `QA/prompt-evidence.json` so downstream review can trace prompt intent before any paid image/video generation happens:

```json
{
  "asset": "path/to/asset.png",
  "image_generation_prompt": "...",
  "negative_prompt": "...",
  "alt_text": "...",
  "foreground": ["..."],
  "midground": ["..."],
  "background": ["..."],
  "must_show": ["..."],
  "must_avoid": ["..."],
  "vision_qa": "PASS / BORDERLINE / FAIL with notes",
  "non_actions": [
    "no automatic publishing",
    "no platform credential storage"
  ]
}
```

This keeps visual generation traceable while allowing the same system to serve any brand, industry, subject, market, and platform mix.
