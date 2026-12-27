---
paths:
  - "**/*.rs"
  - "**/Cargo.toml"
  - "**/Cargo.lock"
  - "**/clippy.toml"
  - "**/rust-toolchain"
  - "**/rust-toolchain.toml"
---

# Rust

**Rule-ID:** RUL-0059

Applies to Rust work or any project with a `Cargo.toml`.

- `cargo fmt`; `cargo clippy` with `clippy::pedantic` and no warnings; `cargo deny` and `cargo audit` in CI; `rust-toolchain.toml` pins the toolchain.
- Library crates define one `thiserror` error enum; application crates use `anyhow` at boundaries; propagate with `?`.
- Never `.unwrap()` outside tests; `expect("reason")` only when the assumption is documented.
- Borrow over clone: `&str` and `&[T]` in signatures. One async runtime per workspace, Tokio by default; never hold a std `Mutex` across `.await`.
- Every `unsafe` block carries a `// SAFETY:` comment, enforced by `undocumented_unsafe_blocks = "deny"`.

Full rule, examples, and rationale: [`standards/rust.md`](../../standards/rust.md). Read it before writing Rust.
