---
id: CHK-0005
name: checklist-performance
description: Algorithmic performance, frontend performance, query optimization, performance budget
categories: [6, 7, 31, 54]
scopes: [frontend, backend, api]
always-load: false
triggers: [performance, complexity, "core web vitals", query, budget, latency]
tags: [performance]
enforced-by: []
version: 1.0.0
---

# Performance Checklist

Covers runtime cost: algorithms, frontend rendering, database queries and performance budgets. Load it for frontend, backend or API changes. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** check the complexity and budgets of every changed hot path.
- **`/review`:** check each item against the diff, and ask for a measurement when a budget may be exceeded.
- **`/assessment`:** check the budgets, query plans and frontend metrics of the implementation.

Category 7 is skipped when no frontend code changed. Category 31 is skipped when no query changed.

## Categories

### 6. Algorithmic Performance

#### Complexity

- [ ] No O of n-squared or worse hidden in nested loops, repeated `.find()`, `.filter()` inside `.map()`
- [ ] No `.find()`, `.includes()`, or `.indexOf()` called inside a loop over another collection. Build a Map or Set first
- [ ] No string concatenation in loops. Collect in array, `.join()` at the end
- [ ] No `Array.shift()` in a while loop (O(n^2) from reindexing). Use a queue, pointer index, or reverse + pop
- [ ] No nested `.reduce()` with spread accumulator, which is O of n-squared from copying. Build the result in one pass with `Object.groupBy`, `Map.groupBy`, `Object.fromEntries`, or `new Map(entries)` instead of copying on every iteration
- [ ] No sorting when only min/max/k-th element is needed. Use a heap or selection algorithm
- [ ] No re-sorting after single insertions. Use binary search + insert or a sorted data structure
- [ ] Sorting only when necessary, using the right algorithm for the data size

#### Data structures

- [ ] Data structures match the dominant operation. See [`standards/algorithmic-complexity.md`](../standards/algorithmic-complexity.md) decision guide
- [ ] Set for membership checks, Map for key-value lookups. Not array scans
- [ ] Queue or deque for FIFO processing. Not array + `.shift()`
- [ ] Heap or priority queue for priority ordering. Not sorted array with re-sort

#### Resource management

- [ ] No unbounded data loaded into memory. Streams or pagination for large datasets
- [ ] No allocations inside hot loops such as object creation, string concatenation, or closures
- [ ] File handles, connections, and streams closed after use
- [ ] No synchronous I/O in async code paths
- [ ] No N+1 query patterns. Batch or join instead
- [ ] No blocking I/O in request handlers

#### Space complexity

- [ ] No unbounded caches. Every Map or object used as cache has a max size, TTL, or LRU eviction
- [ ] No closure leaks: closures in long-lived objects, event handlers, timers, singletons do not capture large scopes
- [ ] No event listener accumulation: listeners registered in loops or hot paths have cleanup
- [ ] Recursive functions have bounded depth or use iteration with explicit stack
- [ ] `.map()` / `.filter()` chains on large datasets use a single loop or generators to avoid intermediate array allocations

**Reference:** [`standards/algorithmic-complexity.md`](../standards/algorithmic-complexity.md), the data structure selection guide and anti-pattern catalog

### 7. Frontend Performance

**Applies when:** frontend code changed.

#### Rendering

- [ ] No unnecessary re-renders. Dependencies in `useEffect`/`useMemo`/`useCallback` correct
- [ ] Large lists virtualized, content-visibility or library when > 100 items
- [ ] No blocking operations on the main thread. CPU-intensive work offloaded to Web Workers
- [ ] Bundle size impact considered. No unnecessarily large dependencies added

#### Performance Budgets

- [ ] Total page weight < 1.5 MB
- [ ] JavaScript, compressed < 300 KB
- [ ] CSS, compressed < 100 KB
- [ ] Above-fold images < 500 KB total
- [ ] Fonts < 100 KB total. Self-hosted, not loaded from external CDNs

#### Core Web Vitals

- [ ] LCP under 2.0s, the budget below the 2.5s threshold. LCP element preloaded with `fetchpriority="high"` and `loading="eager"`. Critical CSS inlined, < 14 KB. No render-blocking JS in `<head>`
- [ ] INP under 150ms, the budget below the 200ms threshold. No tasks > 50ms on main thread. Event handlers complete in < 100ms. Heavy work deferred with `requestIdleCallback`. Visual feedback provided immediately on interaction
- [ ] CLS under 0.05, the budget below the 0.1 threshold. All images and videos have explicit `width`/`height` or `aspect-ratio`. Ads and embeds have `min-height` containers. Dynamic content inserted below viewport, not above. Fonts use `font-display: optional` or matched `size-adjust` metrics. Animations use `transform`/`opacity` only

#### Images

- [ ] Format selection: AVIF for photos, fallback WebP, then JPEG, PNG for transparency, SVG for icons and illustrations
- [ ] Responsive images use `<picture>` with multiple `srcset` breakpoints and `sizes` attribute
- [ ] Below-fold images use `loading="lazy"` and `decoding="async"`

#### Fonts

- [ ] `font-display: swap`, primary or `font-display: optional`. Non-critical
- [ ] Critical fonts preloaded: `<link rel="preload" href="font.woff2" as="font" type="font/woff2" crossorigin>`
- [ ] Variable fonts used when multiple weights are needed. One file instead of many

#### Third-Party Scripts

- [ ] Loaded with `async` or `defer`. No synchronous third-party scripts in critical path
- [ ] Non-essential scripts, analytics, chat widgets deferred until after interaction or DOMContentLoaded

#### SEO

Skip if the project is not a public-facing web application.

- [ ] Every page has a unique `<title>`, 50-60 chars with primary keyword near the beginning
- [ ] Every page has a unique `<meta name="description">`. 150-160 chars
- [ ] Single `<h1>` per page. Heading hierarchy follows logical order, no skipped levels
- [ ] Canonical URL set: `<link rel="canonical" href="...">`
- [ ] Images have descriptive `alt` text and keyword-relevant filenames
- [ ] Structured data, JSON-LD present for the content type such as Article, Product, FAQ, Organization, or BreadcrumbList
- [ ] `robots.txt` allows crawling of public pages, blocks `/admin/`, `/api/`, `/private/`
- [ ] XML sitemap exists, includes only canonical indexable URLs, submitted to Search Console

**Reference:** [`standards/frontend.md`](../standards/frontend.md)

### 31. Query Optimization

- [ ] No `SELECT *`, only needed columns fetched?
- [ ] No N+1 queries? Eager loading or joins used?
- [ ] Pagination on all list endpoints (default + max page size)?
- [ ] Indexes on WHERE, JOIN, ORDER BY columns?
- [ ] Filtering at database level, not in application code?
- [ ] Aggregation at database level, not fetching rows and aggregating in app?
- [ ] Time-range queries: timezone-aware? Not assuming UTC alignment for daily buckets?
- [ ] Time-range boundaries computed at query time from user's local timezone?
- [ ] NoSQL key design distributes writes evenly? No hot partitions?
- [ ] Connection pooling configured? No connection leak, opening without closing?
- [ ] Query plans reviewed with EXPLAIN for new or changed queries? No full table scans on large tables?
- [ ] Write amplification understood? Indexes add write cost proportional to their count.
- [ ] Read replicas used for read-heavy queries that tolerate slight staleness?

**Reference:** [`standards/database.md`](../standards/database.md) covering Query Optimization, Time-Range Queries

### 54. Performance Budget

**Applies when:** frontend changes and API endpoints.

- [ ] Core Web Vitals, JavaScript bundle size, media dimensions and LCP image priority meet the budgets in category 7, Frontend Performance
- [ ] No synchronous DOM manipulation in event handlers
- [ ] API endpoint latency within defined p95 target

**Reference:** [`standards/frontend.md`](../standards/frontend.md) Core Web Vitals section, [`standards/performance-budgets.md`](../standards/performance-budgets.md).

## Neighbours

| Concern | Owner |
|---------|-------|
| Accessibility, moved out of category 7 | [`checklist-frontend.md`](checklist-frontend.md) |
| Capacity and cost at scale | [`checklist-capacity-continuity.md`](checklist-capacity-continuity.md) |
| Caching | [`checklist-data.md`](checklist-data.md) |

## Related Standards

- [`standards/algorithmic-complexity.md`](../standards/algorithmic-complexity.md): data structure selection and anti-patterns
- [`standards/frontend.md`](../standards/frontend.md): rendering and Core Web Vitals
- [`standards/performance-budgets.md`](../standards/performance-budgets.md): the budget numbers behind category 54
- [`standards/database.md`](../standards/database.md): query optimization behind category 31
- [`standards/performance.md`](../standards/performance.md): general performance practice
