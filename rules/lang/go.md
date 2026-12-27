---
paths:
  - "**/*.go"
  - "**/go.mod"
  - "**/go.sum"
  - "**/.golangci.{yml,yaml,toml,json}"
---

# Go

**Rule-ID:** RUL-0058

Applies to Go work or any project with a `go.mod`.

- `gofmt -s` and `goimports`; `go vet ./...`, `staticcheck` and `golangci-lint` clean in CI; `go mod tidy` before every commit.
- Check every `error`; wrap with `fmt.Errorf("op: %w", err)` and inspect with `errors.Is` or `errors.As`; never log an error without returning it.
- `context.Context` is the first parameter on every I/O path and is never stored in a struct; `errgroup.Group` for fan-out that must stop on the first failure.
- Accept interfaces, return concrete types; define interfaces in the consumer's package.
- Table-driven tests with `t.Run`; real implementations over mocks.

Full rule, examples, and rationale: [`standards/go.md`](../../standards/go.md). Read it before writing Go.
