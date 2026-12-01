
# Limitations

## Rule-based structured extraction (Step 5)

- Salary extraction requires an explicit currency and an explicit period. A value such as "$120k" without a period remains unknown.
- The "$" symbol is mapped to USD. Postings using "$" for other dollar currencies may therefore be labelled USD.
- Millions, weekly rates, non-English postings, and ranges written as "USD 120,000" after the number are not recognised.
- Experience extraction only accepts requirement sentences that explicitly describe experience. Sentences about the company's own experience are skipped. The possessive form "years' experience" is not matched.
- Work mode, employment type, and seniority remain unknown when explicit phrases conflict.
- Locations are retained only for "City, Region" strings. Three-part locations are not recognised.
- Seniority is inferred from explicit title and description phrases. Ambiguous titles without a recognised level remain unknown; this is intentional.
- Extraction is rule-based; semantic extraction is not included in this step.

## Step 5 live audit findings

- 778 active jobs processed under extraction version 2; 778 written; zero failures.
- Second version 2 extraction run selected zero jobs, confirming idempotency.
- All 778 active jobs are on extraction version 2, with zero pending.
- Experience evidence audit: 180 extracted values, 180 matching evidence records, zero mismatches.
- Product Manager false positives found in the initial 50-job audit were corrected. Product Manager alone now remains unknown; Staff Product Manager is classified as staff_plus.
- All 11 salary-extracted jobs in the audit sample had explicit currency and period evidence. This sample does not establish that every currency symbol is interpreted correctly across all regions.
- Database CHECK constraints enforce the classification/evidence relationships.
