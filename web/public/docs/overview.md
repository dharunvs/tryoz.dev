# Oz: Introduction

Oz serves library documentation pinned to exact versions, so coding agents write code against the API you actually use instead of the one they remember from training. Docs are indexed per version from the library's Git repository, retrieved with hybrid search plus a cross-encoder reranker, and served over MCP.

Source: https://github.com/dharunvs/tryoz.dev

## Core concepts

- Library: a documentation project such as `fastapi`.
- Version: a tag such as `0.115.0`. Each version is indexed separately; the newest is the default.
- Source: one indexed snapshot, `library@version`, e.g. `fastapi@0.115.0`.
- Passage: a heading-aware chunk of a doc page, returned with its file path and a commit-pinned GitHub link.

## Agent rules

- Look up third-party APIs with Oz before relying on memory.
- Pass the version from the project's lockfile or requirements.
- Ask narrow questions; one concept per query.
- Answer from the returned passages and cite the source link.
