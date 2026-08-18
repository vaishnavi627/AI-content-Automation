# AI Content Publisher

An end-to-end content generation and publishing pipeline made up of two parts:

1. **Streamlit frontend** — a simple web form where a user submits a topic and content type.
2. **n8n automation workflow** (`testing_Automationsupdatedvnewdd.json`) — a 180+ node workflow that generates the content with Claude/Gemini, routes it through an email approval step, and publishes it to LinkedIn, Hashnode, Substack, or Dev.to.

---

## How it works

```
User fills form (Streamlit)
        │  POST JSON payload
        ▼
n8n Webhook Trigger  ──▶  Route by Post Type (Switch)
        │
        ├── Text / Article post   → Claude Content Generator (web search + structured output)
        ├── Image post             → Claude prompt writer → Gemini image generation → upload
        ├── Architecture Diagram   → Claude PlantUML generator → render → fallback/retry on failure
        ├── Job Post                → Claude formatter
        └── Event Post              → Claude formatter
        │
        ▼
Gmail Approval step (sends draft to admin@llmatscale.ai)
        │
   ┌────┴────┐
Approved   Declined
   │            │
   ▼            ▼
Publish to platform   Respond "declined" to webhook
(LinkedIn / Hashnode / Substack / Dev.to)
   │
   ▼
Log to Google Sheets + Google Drive, respond success to webhook
```

The Streamlit app calls the webhook and polls/blocks until n8n responds, showing a step-by-step loading UI (connect → generate → format → await approval → publish) in the meantime.

---

## 1. Streamlit frontend

**File:** `post_generator_app.py` (the Python script pasted into this conversation — save it under this name, or your preferred name, alongside the assets below)

### Features
- Clean, centered form UI with custom CSS for rounded inputs/selects.
- Optional company logo, loaded from `Logo/llm.png` and embedded as base64.
- Optional external stylesheet, loaded from `style.css` if present.
- Fields:
  - **Topic*** — required text prompt for the content.
  - **Post Type** — Image, Technical Blog, Architecture Diagram, Job Post, Event Post.
  - **Platform** — LinkedIn, Hashnode, Substack, Dev.
  - A conditional extra field (URL or free-text) depending on post type.
- Client-side validation (topic required, a real post type selected).
- Animated multi-step "loading" overlay while n8n does its work.
- Result handling: shows success/warning messages, and surfaces title/URL fields returned by n8n for image/article posts.
- Friendly handling of n8n timeout (`524`) and other server errors, with a collapsible technical-details panel.

### Requirements
```
streamlit
requests
```
Install with:
```bash
pip install streamlit requests
```

### Project layout
```
project/
├── post_generator_app.py
├── style.css            # optional, custom styling
└── Logo/
    └── llm.png           # optional, company logo
```

### Configuration
The webhook URL is hard-coded near the top of the script:
```python
WEBHOOK_URL = 'https://n8n.llmatscale.ai/webhook-test/e1e9a75e-172b-4b25-93ba-e1f27744a78c'
```
This currently points at the **test** webhook endpoint. Before going live, swap it for the production endpoint:
```
https://n8n.llmatscale.ai/webhook/e1e9a75e-172b-4b25-93ba-e1f27744a78c
```
(Both URLs correspond to the same `Webhook Trigger` node — path ID `e1e9a75e-172b-4b25-93ba-e1f27744a78c` — in the n8n workflow; n8n exposes `webhook-test/...` while a workflow is open for testing, and `webhook/...` once it is active.)

> **Note:** the `post_type` values sent from the UI ("Image", "Technical Blog", "Architecture Diagram", "Job Post", "Event Post") are title-cased, but the conditional field logic in the script currently checks for lowercase values (`"image"`, `"article"`, `"diagram"`, `"jobpost"`, `"eventpost"`). As written, none of those `elif` branches will match, so the optional extra field never appears. Fix by matching the exact strings used in the `st.selectbox`, e.g. `if post_type == "Image": ...`.

### Running it
```bash
streamlit run post_generator_app.py
```

---

## 2. n8n workflow — `testing_Automationsupdatedvnewdd.json`

A large automation (183 nodes) triggered by the same webhook the Streamlit app posts to. Broad stages:

| Stage | What happens |
|---|---|
| **Trigger** | `Webhook Trigger` receives `{ user_prompt, post_type, article, platform }`. |
| **Routing** | `Route by Post Type` (Switch) sends the payload down one of several branches depending on content type. |
| **Content generation** | Multiple `Claude Content Generator*` AI Agent nodes (Anthropic Chat Model + web search tool + structured output parser) draft the copy per platform/post type. `Nuance Synthesis Patch` agents refine article tone. |
| **Image generation** | `Generate an image*` nodes (Google Gemini) create images; `Upload the image*` / `1. Register Upload*` HTTP nodes push them to hosting (imgbb / platform-specific upload endpoints). |
| **Diagram generation** | `AI Agent - Diagram Generator` (Claude) writes PlantUML, `Clean PlantUML Code` sanitizes it, `Render Diagram` calls a rendering service, with `Check Render Success` → `Fallback Simplify` → `Retry Render` for resilience. |
| **Human approval** | `Gmail Approval - Diagram*` nodes email a draft to `admin@llmatscale.ai`; `Approved? *` (If) nodes branch on the approval response. |
| **Publishing** | Platform-specific HTTP nodes: `Post to Linkedin*`, `POST TO HASNODE*`, Substack `Create Draft*` / `Publish Draft*`, and Dev.to equivalents. |
| **Bookkeeping** | `Update Image Status to Posted*` and `Log Generated Idea (Article/Image)` write back to Google Sheets; `Upload Diagram to Drive` / `Share Diagram Public` store diagrams in Google Drive; `Fetch Recent Ideas` + `Format Past Ideas Text` feed prior topics back into future prompts so the AI avoids repeating itself. |
| **Response** | `Respond Success *` / `Respond Declined *` nodes return the final JSON (`success`, `message`, `title`, `article_url`, etc.) that the Streamlit app parses. |

### Known limitation (documented in-workflow via sticky note)
The `past_ideas` field passed into the AI only tracks previously used **text** ideas/titles — there's no persisted history of past **images**, so prompts that ask the model to "vary from previous images" can't actually be enforced across runs.

### Required n8n credentials
To import and run this workflow you will need to configure, in n8n's credential manager:
- **Anthropic** (Claude models used by the various `lmChatAnthropic` nodes)
- **Google Gemini** (image generation)
- **Google Sheets** and **Google Drive** (idea history, status tracking, diagram storage)
- **Gmail** (approval emails)
- **LinkedIn**, **Hashnode**, **Substack**, **Dev.to** API access (via HTTP Request nodes — check each node's auth/header configuration)
- Any image-hosting service used by the "Upload the image" / imgbb nodes

### Import instructions
1. In n8n: **Workflows → Import from File** → select `testing_Automationsupdatedvnewdd.json`.
2. Reassign credentials on each node that requires them (imported workflows do not carry credentials).
3. Activate the workflow to expose the production webhook URL (`.../webhook/e1e9a75e-172b-4b25-93ba-e1f27744a78c`), or use "Test workflow" for the `-test` URL.
4. Update `WEBHOOK_URL` in the Streamlit app to match.

---

## End-to-end setup checklist
- [ ] Import the n8n workflow and attach credentials.
- [ ] Activate the workflow (or run in test mode) to get a live webhook URL.
- [ ] Update `WEBHOOK_URL` in `post_generator_app.py`.
- [ ] Fix the `post_type` casing mismatch described above if you want the optional extra field to display.
- [ ] Add `style.css` and `Logo/llm.png` if you want the custom branding (both optional — the app degrades gracefully without them).
- [ ] `pip install streamlit requests` and `streamlit run post_generator_app.py`.
- [ ] Submit a test post and confirm the Gmail approval email arrives at `admin@llmatscale.ai`.
