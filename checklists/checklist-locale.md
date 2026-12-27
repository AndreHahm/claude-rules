---
id: CHK-0015
name: checklist-locale
description: Time zone and calendar correctness, numerical precision, internationalization edge cases
categories: [59, 60, 61]
scopes: [i18n, commerce]
always-load: false
triggers: [timezone, date, currency, money, locale, translation, rtl]
tags: [i18n]
enforced-by: []
version: 1.0.0
---

# Locale Checklist

Covers values that change meaning with place and precision: time zones, money, numbers and localized text. Load it for date, currency, number or translation changes. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** trace every date, amount and localized string through these categories.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the storage, arithmetic and formatting rules of the implementation.

Category 61 is skipped for a product that ships in one language.

## Categories

### 59. Time Zone and Calendar Correctness

#### Storage

- [ ] Timestamps stored in UTC at the database layer, never local time
- [ ] Time zone offset captured separately when the user's local context matters
- [ ] DST transitions handled by storing UTC and computing local on render

#### Comparison and Arithmetic

- [ ] Date arithmetic crosses DST boundaries without producing 23-hour or 25-hour days
- [ ] Calendar math, add 1 month, end of month uses a date library, never raw arithmetic
- [ ] Recurring schedules account for DST transitions at the user's location

#### Formatting

- [ ] All user-facing dates render in the user's locale and time zone
- [ ] System logs and audit trails render in UTC with explicit `Z` suffix
- [ ] ISO 8601 used for machine-to-machine date interchange

### 60. Numerical Precision

#### Money

- [ ] Monetary amounts stored as integer minor units, cents, never floats
- [ ] Currency code stored alongside every monetary amount
- [ ] Rounding rule, banker's, half-up, truncate explicit at every conversion

#### Floating Point

- [ ] Float comparison uses an epsilon, never `==`
- [ ] Sums of floats use Kahan summation when precision matters
- [ ] Decimal types such as `BigDecimal` or `Decimal` used for tax, interest, and unit conversions

#### Integer Overflow

- [ ] Counters and IDs sized to outlast the system. I64 or larger for monotonic counters
- [ ] Arithmetic on user-supplied integers checked for overflow at the boundary

### 61. Internationalization Edge Cases

#### Text

- [ ] String length measured in grapheme clusters, never UTF-16 code units, when displayed to users
- [ ] Sorting uses locale-aware comparison, never byte order
- [ ] Case conversion routes through Unicode such as Turkish dotless i, or German ß

#### Bidirectional and RTL

- [ ] UI mirrors correctly for Arabic, Hebrew, Persian
- [ ] Bidirectional override characters stripped from user input
- [ ] Mixed LTR/RTL strings render with explicit Unicode markers

#### Plural and Gender

- [ ] Plural rules cover the locale such as Russian has six plural forms, or Arabic has six
- [ ] Gendered translations supplied for languages that require them

## Neighbours

| Concern | Owner |
|---------|-------|
| Correctness in general | [`checklist-code-fundamentals.md`](checklist-code-fundamentals.md) |
| Browser and device diversity | [`checklist-frontend.md`](checklist-frontend.md) |

## Related Standards

- [`standards/i18n-l10n.md`](../standards/i18n-l10n.md): internationalization and localization
- [`standards/i18n-regional-variants.md`](../standards/i18n-regional-variants.md): regional variants of a language
