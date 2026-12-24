# Contributing

Work in small, reviewable changes. Preserve existing data and add versioned migrations for schema changes. Use synthetic fixtures only. Never commit credentials, patient records or local databases.

Run the test and evaluation commands in docs/TESTING_GUIDE.md. Update API and operating documentation when behavior changes. Review ownership checks, input validation and error messages for every new endpoint.

Keep external services disabled by default. Document data flows, cost controls and failure behavior before enabling an integration.
