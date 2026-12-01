# Limitations

## Rule-based structured extraction (Step 5)

- Salary extraction requires an explicit currency and an explicit period. A value such as "$120k" without a period remains unknown.
- The "$" symbol is mapped to USD. Postings using "$" for other dollar currencies may therefore be labelled USD.
- Millions, weekly rates, non-English postings, and ranges written as "USD 120,000" after the number are not recognised.
- Experience extraction only accepts requirement sentences that explicitly describe experience. Sentences about the company's own experience are skipped. The possessive form "years' experience" is not matched.
- Work mode, employment type, and seniority remain unknown when explicit phrases conflict.
- Locations are retained only for "City, Region" strings. Three-part locations are not recognised.
- Extraction is rule-based; semantic extraction is not included in this step.

## Step 5 live audit findings

- 778 active jobs processed; 778 written; zero failures.
- Second extraction run selected zero jobs, confirming idempotency.
- Database evidence-integrity check found zero non-literal evidence strings.
- A manual sample of 50 jobs identified four seniority false positives involving the word "Manager" in product-management job titles. The seniority rules should distinguish job function from management seniority.
- All 11 salary-extracted jobs in the audit sample had explicit currency and period evidence. This sample does not establish that every currency symbol is interpreted correctly across all regions.
