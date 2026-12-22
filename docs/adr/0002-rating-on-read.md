# ADR-02. Calculating the rating when it is read

Status: accepted for the MVP. Date: December 2026.

**Issue.** Search results need a mean score and a review count for every specialist, and hiding a review must change both at once. Linked requirements: FR-04, FR-10, BR-05, NFR-06, S4, S5.

**Criteria.** The rating always matches the published reviews; search stays under 2 s with 1,000 profiles; little code for one developer.

| Option | Always correct | Speed | Extra work |
|---|---|---|---|
| Calculate in the search query | Yes, there is no second copy | 95th percentile 35 ms in the first check | None |
| Store mean and count in the profile | Only if every write path updates them | Faster, one table | Updates after a review, hiding and any admin edit |
| Cached value (Redis or a materialised view) | Late by the refresh time | Fastest | One more service or a refresh job |

**Decision.** The search query calculates the rating.

**Trade-offs and consequences.** Each search does more work in the database. A first measurement with 1,000 profiles and 10,000 reviews gave a median of 26 ms and a 95th percentile of 35 ms for the full list (backend/poc/measure_search.py). This check had one user and no network, so it does not replace the S5 load test. If S5 fails, I will store the mean and count and rebuild them from the reviews.
