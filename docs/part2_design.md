# Part 2 Design

## Human Review Tool

I chose `Label Studio` as the human review UI.

Reason:
- open-source
- easy to run locally
- flexible enough to review both low-confidence fields and degraded text blocks
- supports webhook callbacks, which makes it practical to connect reviewer decisions back into the backend

For this prototype, the extraction pipeline, backend, and frontend are kept in the same repo, while Label Studio runs as a separate local review service. This keeps the extraction and review integration simple, while still using a dedicated tool for human validation.

Review UI screenshot:

![Human review demo](./human_review_demo.png)

## Human Review Flow

Current implemented flow:

```text
User uploads PDF
        |
        v
Backend saves PDF and runs extraction pipeline
        |
        v
Backend writes:
- parsed JSON
- extraction JSON
- review task JSON
- page screenshot assets when source_page is known
        |
        v
Backend auto-imports review tasks into Label Studio
        |
        v
Reviewer opens task in Label Studio
- sees task metadata
- sees full PDF
- sees page image when available
        |
        v
Reviewer selects:
- Correct
- Needs Correction
- Unclear
        |
        v
Label Studio webhook calls backend
        |
        v
Backend updates reviewed output and writes:
- <name>_reviewed.json
```

## Local Architecture

Monorepo structure:

```text
src/finacplus_ai/   # extraction pipeline
apps/backend/       # upload API, pipeline trigger, webhook receiver, asset serving
apps/frontend/      # minimal local UI
```

## Why I Included a Backend

Reason:
- the reviewer needs document context, not just JSON
- the system needs a place to:
  - run the pipeline
  - store results
  - serve review images
  - receive webhook feedback

With this setup, the system becomes a real pipeline. A document can be uploaded, extracted, routed to human review when needed, and then updated automatically when the reviewer submits feedback. That makes the review step part of the system itself, not a manual process outside it.

## Label Studio Task Shape

I export one task per review item.

Reason:
- easier to review one issue at a time
- easier to map review feedback back into backend state

Task categories:
- `low_confidence_field`
- `degraded_block`

Each task contains:
- `document_id`
- `document`
- `task_type`
- `field_name`
- `value`
- `text`
- `source_page`
- `confidence`
- `reason`
- `pdf`
- `image`

Why this shape:
- it keeps each review decision isolated
- it maps cleanly to a webhook update
- it works for both missing-field review and degraded-text review

The `pdf` field is a backend-served URL for the full source PDF. The `image` field is a backend-served page screenshot URL when a numeric `source_page` is available. If `source_page` is `null`, the reviewer still has the full PDF available inside Label Studio.

## Label Studio Config

```xml
<View>
  <View style="padding: 16px;">
    <Header value="FinacPlus Extraction Review" />
    <PDF name="pdf" value="$pdf" />
    <Image name="image" value="$image"/>
    <Text name="document" value="$document" />
    <Text name="task_type" value="$task_type" />
    <Text name="field_name" value="$field_name" />
    <Text name="value" value="$value" />
    <Text name="text" value="$text" />
    <Text name="confidence" value="$confidence" />
    <Text name="reason" value="$reason" />
    <Text name="source_page" value="$source_page" />

    <Choices name="review_status" toName="pdf" choice="single-radio">
      <Choice value="Correct" />
      <Choice value="Needs Correction" />
      <Choice value="Unclear" />
    </Choices>

    <TextArea
      name="corrected_value"
      toName="pdf"
      placeholder="Enter corrected value or corrected text if needed"
      editable="true"
      maxSubmissions="1"
    />
  </View>
</View>
```

## Review-State Behavior

### `Correct`

Backend action:
- keep the extracted value unchanged
- write or preserve the reviewed output as `<name>_reviewed.json`
- store the webhook payload as local review history

### `Needs Correction`

Backend action:
- update the relevant item inside `reviewed_json`
- preserve the original extraction in the original extraction JSON
- write the updated reviewed result to `<name>_reviewed.json`
- store the corrected value and raw webhook payload in local review history

### `Unclear`

Backend action:
- mark the document as `escalated`
- do not overwrite the extracted value automatically

Reason:
- ambiguous evidence should not be auto-resolved

## CI/CD Plan

- Code changes would be proposed through `Forgejo`.
- `Jenkins` would run validation checks before any extraction change is approved for release.
- The purpose of those checks is to make sure a change does not silently reduce extraction quality, break the JSON schema, or disrupt the review workflow.
- Before a change is accepted, the system should re-run extraction on a small set of known sample documents and compare the results against expected outputs.
- That validation should confirm:
  - required fields are still present
  - schema structure is still valid
  - known edge cases such as corrections, missing values, and review-task generation still behave as expected
- Human-reviewed corrections should feed back into this process.
- Once enough real reviewed examples exist, they should be added to the evaluation set so future changes are checked against real operational mistakes, not only synthetic test cases.
- From a business sign-off perspective, no extraction change should be released unless:
  - automated checks pass on known documents
  - reviewed examples still behave correctly
  - the release is explicitly approved before production

## Definition of Retraining

- In this prototype, `retraining` means improving the system from reviewer feedback without immediately fine-tuning a model.
- In practice, that would include:
  - refining prompts
  - improving extraction rules
  - improving table interpretation rules
  - adding reviewed examples to the evaluation set
- The goal is to reduce repeated mistakes by using real reviewer feedback to improve future runs.
- If enough high-quality reviewed data accumulates later, a more formal fine-tuning or calibration step could be added.

## Operator Explanation

- When the system is unsure about a value, it sends that item to a review queue instead of silently trusting it.
- The reviewer opens the task in Label Studio, checks the extracted value against the source PDF or page image, and selects `Correct`, `Needs Correction`, or `Unclear`.
- If the reviewer provides a correction, the backend writes an updated reviewed output file while preserving the original extraction separately.
- That reviewed result becomes the version the business should use.
- Over time, repeated reviewer decisions create better evaluation examples and help improve future extraction quality.
